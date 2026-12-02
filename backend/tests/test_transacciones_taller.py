"""Pruebas sin BD para órdenes, totales y movimientos de inventario.

Las sesiones son dobles controlados: permiten comprobar qué se agrega, cuándo
se confirma y que los errores terminen en ``rollback`` sin tocar Aiven.
"""

from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app.models import (
    Bitacora,
    Cliente,
    DetalleOrden,
    HistorialEtapa,
    MovimientoInventario,
    OrdenServicio,
    Refaccion,
    Servicio,
    Usuario,
)
from app.routers.ordenes import (
    _recalcular_totales,
    avanzar_etapa,
    registrar_avance,
)
from app.routers.refacciones import surtir_inventario
from app.schemas.ordenes import AvanceMecanicoIn
from app.schemas.refacciones import EntradaInventarioIn


def resultado(valor, *, coleccion: bool = False) -> Mock:
    """Resultado SQLAlchemy mínimo con ``first`` o ``all``."""
    salida = Mock()
    if coleccion:
        salida.all.return_value = valor
    else:
        salida.first.return_value = valor
    return salida


def orden_prueba() -> OrdenServicio:
    return OrdenServicio(
        id=1,
        cliente=Cliente(
            id=1,
            nombre="Cliente de prueba",
            descuento_mano_obra=Decimal("10.00"),
        ),
        cliente_id=1,
        vehiculo_id=1,
        mecanico_id=5,
        estado="Recibido",
        activo=True,
    )


def mecanico_prueba() -> Usuario:
    return Usuario(
        id=5,
        nombre="Mecánico de prueba",
        rol="Mecanico",
        mecanico_id=5,
        activo=True,
    )


class TotalesOrdenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.reautorizacion = patch("app.routers.ordenes._evaluar_reautorizacion")
        self.reautorizacion.start()

    def tearDown(self) -> None:
        self.reautorizacion.stop()

    def test_calcula_piezas_descuento_vip_iva_y_total(self) -> None:
        orden = orden_prueba()
        lineas = [
            DetalleOrden(
                refaccion_id=1,
                cantidad=2,
                precio_unitario=Decimal("1000.00"),
            ),
            DetalleOrden(
                servicio_id=1,
                cantidad=2,
                precio_unitario=Decimal("1000.00"),
            ),
        ]
        db = Mock()
        db.scalars.return_value = resultado(lineas, coleccion=True)

        _recalcular_totales(db, orden)

        self.assertEqual(Decimal("2000.00"), orden.total_piezas)
        self.assertEqual(Decimal("1800.00"), orden.total_mano_obra)
        self.assertEqual(Decimal("3800.00"), orden.subtotal)
        self.assertEqual(Decimal("608.00"), orden.iva)
        self.assertEqual(Decimal("4408.00"), orden.total)

    def test_sin_lineas_todos_los_totales_quedan_en_cero(self) -> None:
        orden = orden_prueba()
        db = Mock()
        db.scalars.return_value = resultado([], coleccion=True)

        _recalcular_totales(db, orden)

        self.assertEqual(Decimal("0.00"), orden.total_piezas)
        self.assertEqual(Decimal("0.00"), orden.total_mano_obra)
        self.assertEqual(Decimal("0.00"), orden.subtotal)
        self.assertEqual(Decimal("0.00"), orden.iva)
        self.assertEqual(Decimal("0.00"), orden.total)

    def test_redondea_el_iva_a_centavos(self) -> None:
        orden = orden_prueba()
        orden.cliente.descuento_mano_obra = Decimal("0.00")
        db = Mock()
        db.scalars.return_value = resultado(
            [
                DetalleOrden(
                    servicio_id=1,
                    cantidad=1,
                    precio_unitario=Decimal("0.05"),
                )
            ],
            coleccion=True,
        )

        _recalcular_totales(db, orden)

        self.assertEqual(Decimal("0.05"), orden.subtotal)
        self.assertEqual(Decimal("0.01"), orden.iva)
        self.assertEqual(Decimal("0.06"), orden.total)


class RegistrarAvanceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.reautorizacion = patch("app.routers.ordenes._evaluar_reautorizacion")
        self.reautorizacion.start()

    def tearDown(self) -> None:
        self.reautorizacion.stop()

    def test_registra_consumo_mano_de_obra_etapa_y_bitacora_atomicamente(self) -> None:
        orden = orden_prueba()
        refaccion = Refaccion(
            id=3,
            nombre="Filtro",
            stock_actual=10,
            precio_venta=Decimal("500.00"),
            activo=True,
        )
        servicio = Servicio(
            id=4,
            nombre="Cambio de filtro",
            precio_mano_obra=Decimal("1000.00"),
            activo=True,
        )
        lineas = [
            DetalleOrden(
                refaccion_id=3,
                cantidad=2,
                precio_unitario=Decimal("500.00"),
            ),
            DetalleOrden(
                servicio_id=4,
                cantidad=1,
                precio_unitario=Decimal("1000.00"),
            ),
        ]
        db = Mock()
        db.scalars.side_effect = [
            resultado(orden),
            resultado(refaccion),
            resultado(lineas, coleccion=True),
            resultado(orden),
        ]
        db.get.return_value = servicio
        payload = AvanceMecanicoIn(
            diagnostico="Filtro obstruido",
            etapa_nueva="Diagnostico",
            refacciones=[{"refaccion_id": 3, "cantidad": 2}],
            servicios=[{"servicio_id": 4, "cantidad": 1}],
        )
        esperado = object()

        with patch(
            "app.routers.ordenes.orden_detalle_visible", return_value=esperado
        ):
            salida = registrar_avance(1, payload, mecanico_prueba(), db)

        self.assertIs(esperado, salida)
        self.assertEqual("Diagnostico", orden.estado)
        self.assertEqual("Filtro obstruido", orden.diagnostico)
        self.assertEqual(8, refaccion.stock_actual)
        self.assertEqual(Decimal("1000.00"), orden.total_piezas)
        self.assertEqual(Decimal("900.00"), orden.total_mano_obra)
        self.assertEqual(Decimal("1900.00"), orden.subtotal)
        self.assertEqual(Decimal("304.00"), orden.iva)
        self.assertEqual(Decimal("2204.00"), orden.total)

        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertEqual(2, sum(isinstance(x, DetalleOrden) for x in agregados))
        self.assertEqual(1, sum(isinstance(x, HistorialEtapa) for x in agregados))
        self.assertEqual(1, sum(isinstance(x, Bitacora) for x in agregados))
        movimiento = next(x for x in agregados if isinstance(x, MovimientoInventario))
        self.assertEqual("Salida", movimiento.tipo)
        self.assertEqual(2, movimiento.cantidad)
        db.commit.assert_called_once_with()
        db.rollback.assert_not_called()

    def test_stock_insuficiente_no_modifica_ni_confirma(self) -> None:
        orden = orden_prueba()
        refaccion = Refaccion(
            id=3,
            nombre="Turbo",
            stock_actual=1,
            precio_venta=Decimal("500.00"),
            activo=True,
        )
        db = Mock()
        db.scalars.side_effect = [resultado(orden), resultado(refaccion)]
        payload = AvanceMecanicoIn(
            refacciones=[{"refaccion_id": 3, "cantidad": 2}]
        )

        with self.assertRaises(HTTPException) as error:
            registrar_avance(1, payload, mecanico_prueba(), db)

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("Stock insuficiente", error.exception.detail)
        self.assertEqual(1, refaccion.stock_actual)
        self.assertEqual("Recibido", orden.estado)
        db.add.assert_not_called()
        db.commit.assert_not_called()
        db.rollback.assert_not_called()

    def test_mecanico_no_puede_retroceder_la_etapa(self) -> None:
        orden = orden_prueba()
        orden.estado = "Diagnostico"
        db = Mock()
        db.scalars.return_value = resultado(orden)
        payload = AvanceMecanicoIn(etapa_nueva="Recibido")

        with self.assertRaises(HTTPException) as error:
            registrar_avance(1, payload, mecanico_prueba(), db)

        self.assertEqual(400, error.exception.status_code)
        self.assertEqual("Diagnostico", orden.estado)
        db.add.assert_not_called()
        db.commit.assert_not_called()

    def test_error_de_trigger_hace_rollback_y_devuelve_422(self) -> None:
        orden = orden_prueba()
        db = Mock()
        db.scalars.side_effect = [resultado(orden), resultado([], coleccion=True)]
        original = SimpleNamespace(
            pgcode="P0001",
            diag=SimpleNamespace(message_primary="Regla de detalle inválida"),
        )
        db.commit.side_effect = DBAPIError("INSERT", {}, original)
        payload = AvanceMecanicoIn(diagnostico="Nuevo diagnóstico")

        with self.assertRaises(HTTPException) as error:
            registrar_avance(1, payload, mecanico_prueba(), db)

        self.assertEqual(422, error.exception.status_code)
        self.assertEqual("Regla de detalle inválida", error.exception.detail)
        db.rollback.assert_called_once_with()


class AvanzarEtapaTest(unittest.TestCase):
    def setUp(self) -> None:
        self.reautorizacion = patch("app.routers.ordenes._evaluar_reautorizacion")
        self.reautorizacion.start()

    def tearDown(self) -> None:
        self.reautorizacion.stop()

    def test_avanza_y_recalcula_antes_de_confirmar(self) -> None:
        orden = orden_prueba()
        db = Mock()
        db.scalars.side_effect = [
            resultado(orden),
            resultado([], coleccion=True),
        ]
        esperado = object()

        with patch("app.routers.ordenes.orden_visible", return_value=esperado):
            salida = avanzar_etapa(1, mecanico_prueba(), db)

        self.assertIs(esperado, salida)
        self.assertEqual("Diagnostico", orden.estado)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, HistorialEtapa) for x in agregados))
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()
        db.rollback.assert_not_called()

    def test_error_al_confirmar_hace_rollback(self) -> None:
        orden = orden_prueba()
        db = Mock()
        db.scalars.side_effect = [
            resultado(orden),
            resultado([], coleccion=True),
        ]
        db.commit.side_effect = SQLAlchemyError("falla simulada")

        with self.assertRaises(HTTPException) as error:
            avanzar_etapa(1, mecanico_prueba(), db)

        self.assertEqual(500, error.exception.status_code)
        db.rollback.assert_called_once_with()


class InventarioTest(unittest.TestCase):
    def setUp(self) -> None:
        self.refaccion = Refaccion(
            id=3,
            nombre="Filtro",
            stock_actual=10,
            activo=True,
        )
        self.usuario = Usuario(
            id=2,
            nombre="Recepción de prueba",
            rol="Recepcion",
            activo=True,
        )
        self.payload = EntradaInventarioIn(cantidad=5, motivo="Compra recibida")

    def test_surtir_suma_stock_y_registra_movimiento_y_bitacora(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.refaccion)

        salida = surtir_inventario(3, self.payload, self.usuario, db)

        self.assertIs(self.refaccion, salida)
        self.assertEqual(15, self.refaccion.stock_actual)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        movimiento = next(x for x in agregados if isinstance(x, MovimientoInventario))
        self.assertEqual("Entrada", movimiento.tipo)
        self.assertEqual(5, movimiento.cantidad)
        self.assertEqual("Compra recibida", movimiento.motivo)
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()
        db.rollback.assert_not_called()

    def test_error_al_surtir_hace_rollback(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.refaccion)
        db.commit.side_effect = SQLAlchemyError("falla simulada")

        with self.assertRaises(HTTPException) as error:
            surtir_inventario(3, self.payload, self.usuario, db)

        self.assertEqual(500, error.exception.status_code)
        db.rollback.assert_called_once_with()


class ValidacionAvanceTest(unittest.TestCase):
    def test_rechaza_refacciones_y_servicios_repetidos(self) -> None:
        with self.assertRaises(ValidationError):
            AvanceMecanicoIn(
                refacciones=[
                    {"refaccion_id": 3, "cantidad": 1},
                    {"refaccion_id": 3, "cantidad": 2},
                ]
            )
        with self.assertRaises(ValidationError):
            AvanceMecanicoIn(
                servicios=[
                    {"servicio_id": 4, "cantidad": 1},
                    {"servicio_id": 4, "cantidad": 1},
                ]
            )


if __name__ == "__main__":
    unittest.main()
