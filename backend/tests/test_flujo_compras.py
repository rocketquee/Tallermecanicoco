"""Pruebas del flujo Borrador → Aprobada → Enviada → Recibida (PRV-07)."""

from datetime import datetime
from decimal import Decimal
import unittest
from unittest.mock import Mock

from fastapi import HTTPException, Response
from sqlalchemy.exc import SQLAlchemyError

from app.models import (
    Bitacora,
    Compra,
    DetalleCompra,
    MovimientoInventario,
    OrdenServicio,
    Proveedor,
    Refaccion,
    Usuario,
)
from app.routers.compras import (
    aprobar_compra,
    crear_compra_desde_alerta,
    enviar_compra,
    recibir_compra,
)
from app.schemas.compras import CompraAlertaIn


def resultado(valor) -> Mock:
    salida = Mock()
    salida.first.return_value = valor
    return salida


def compra_prueba(estado: str) -> Compra:
    proveedor = Proveedor(id=1, nombre="Proveedor DEMO", moneda="MXN")
    refaccion = Refaccion(id=1, nombre="Pieza DEMO", stock_actual=10, activo=True)
    return Compra(
        id=1,
        proveedor=proveedor,
        proveedor_id=1,
        estado=estado,
        moneda_original="MXN",
        tipo_cambio=Decimal("1"),
        total_moneda_original=Decimal("1000.00"),
        total_mxn=Decimal("1000.00"),
        fecha_pedido=datetime(2026, 12, 1, 12, 0),
        activo=True,
        detalles=[
            DetalleCompra(
                id=1,
                compra_id=1,
                refaccion_id=1,
                refaccion=refaccion,
                cantidad=5,
                precio_unitario_moneda=Decimal("200.00"),
                activo=True,
            )
        ],
    )


class AprobarCompraTest(unittest.TestCase):
    def test_aprueba_y_registra_usuario_fecha_y_bitacora(self) -> None:
        compra = compra_prueba("Borrador")
        admin = Usuario(id=1, nombre="Administrador", rol="Administrador")
        db = Mock()
        db.scalars.return_value = resultado(compra)

        salida = aprobar_compra(1, admin, db)

        self.assertEqual("Aprobada", salida.estado)
        self.assertEqual("Administrador", salida.aprobado_por)
        self.assertIsNotNone(compra.fecha_aprobacion)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()

    def test_no_aprueba_una_compra_que_cambio_de_estado(self) -> None:
        compra = compra_prueba("Enviada")
        db = Mock()
        db.scalars.return_value = resultado(compra)

        with self.assertRaises(HTTPException) as error:
            aprobar_compra(1, Usuario(id=1, nombre="Admin"), db)

        self.assertEqual(409, error.exception.status_code)
        db.commit.assert_not_called()

    def test_error_al_aprobar_hace_rollback(self) -> None:
        compra = compra_prueba("Borrador")
        db = Mock()
        db.scalars.return_value = resultado(compra)
        db.commit.side_effect = SQLAlchemyError("falla simulada")

        with self.assertRaises(HTTPException) as error:
            aprobar_compra(1, Usuario(id=1, nombre="Admin"), db)

        self.assertEqual(500, error.exception.status_code)
        db.rollback.assert_called_once_with()


class EnviarCompraTest(unittest.TestCase):
    def test_envia_una_compra_aprobada_sin_orden_ligada(self) -> None:
        compra = compra_prueba("Aprobada")
        db = Mock()
        db.scalars.return_value = resultado(compra)

        salida = enviar_compra(1, Usuario(id=1, nombre="Admin"), db)

        self.assertEqual("Enviada", salida.estado)
        db.commit.assert_called_once_with()

    def test_piezas_caras_exige_anticipo_del_50_porciento(self) -> None:
        compra = compra_prueba("Aprobada")
        compra.orden_id = 1
        orden = OrdenServicio(id=1, total_piezas=Decimal("30000.00"))

        for anticipo, debe_pasar in ((Decimal("14999.00"), False), (Decimal("15000.00"), True)):
            with self.subTest(anticipo=anticipo):
                compra.estado = "Aprobada"
                db = Mock()
                db.scalars.return_value = resultado(compra)
                db.get.return_value = orden
                db.scalar.side_effect = ["25000", anticipo]

                if debe_pasar:
                    salida = enviar_compra(1, Usuario(id=1, nombre="Admin"), db)
                    self.assertEqual("Enviada", salida.estado)
                else:
                    with self.assertRaises(HTTPException) as error:
                        enviar_compra(1, Usuario(id=1, nombre="Admin"), db)
                    self.assertEqual(409, error.exception.status_code)
                    self.assertIn("15000.00", error.exception.detail)
                    db.commit.assert_not_called()


class RecibirCompraTest(unittest.TestCase):
    def test_recibe_y_suma_inventario_con_movimiento(self) -> None:
        compra = compra_prueba("Enviada")
        refaccion = compra.detalles[0].refaccion
        db = Mock()
        db.scalars.side_effect = [resultado(compra), resultado(refaccion)]

        salida = recibir_compra(1, Usuario(id=1, nombre="Admin"), db)

        self.assertEqual("Recibida", salida.estado)
        self.assertEqual(15, refaccion.stock_actual)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        movimiento = next(x for x in agregados if isinstance(x, MovimientoInventario))
        self.assertEqual("Entrada", movimiento.tipo)
        self.assertEqual(5, movimiento.cantidad)
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()

    def test_no_duplica_inventario_en_una_segunda_recepcion(self) -> None:
        compra = compra_prueba("Recibida")
        refaccion = compra.detalles[0].refaccion
        db = Mock()
        db.scalars.return_value = resultado(compra)

        with self.assertRaises(HTTPException) as error:
            recibir_compra(1, Usuario(id=1, nombre="Admin"), db)

        self.assertEqual(409, error.exception.status_code)
        self.assertEqual(10, refaccion.stock_actual)
        db.add.assert_not_called()
        db.commit.assert_not_called()


class CompraDesdeAlertaTest(unittest.TestCase):
    def test_crea_borrador_con_el_proveedor_habitual(self) -> None:
        proveedor = Proveedor(id=1, nombre="Proveedor DEMO", moneda="MXN", activo=True)
        refaccion = Refaccion(
            id=1,
            nombre="Pieza DEMO",
            stock_actual=1,
            stock_minimo=2,
            precio_costo=Decimal("100.00"),
            proveedor_id=1,
            activo=True,
        )
        db = Mock()
        db.get.side_effect = [refaccion, proveedor, refaccion]

        def asignar_id() -> None:
            compra = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Compra)
            )
            compra.id = 5
            compra.fecha_pedido = datetime(2026, 12, 1, 12, 0)

        db.flush.side_effect = asignar_id

        def cargar_refaccion(compra) -> None:
            compra.activo = True
            compra.proveedor = proveedor
            compra.detalles = [
                DetalleCompra(
                    id=8,
                    refaccion_id=1,
                    refaccion=refaccion,
                    cantidad=5,
                    precio_unitario_moneda=Decimal("100.00"),
                )
            ]

        db.refresh.side_effect = cargar_refaccion
        salida = crear_compra_desde_alerta(
            CompraAlertaIn(refaccion_id=1, cantidad=5),
            Response(),
            Usuario(id=1, nombre="Admin"),
            db,
        )

        self.assertEqual("Borrador", salida.estado)
        self.assertEqual("Proveedor DEMO", salida.proveedor_nombre)
        self.assertEqual(5, salida.detalles[0].cantidad)
        db.commit.assert_called_once_with()

    def test_rechaza_stock_sano_y_refaccion_sin_proveedor(self) -> None:
        refaccion = Refaccion(id=1, stock_actual=3, stock_minimo=2, activo=True)
        db = Mock()
        db.get.return_value = refaccion

        with self.assertRaises(HTTPException) as error:
            crear_compra_desde_alerta(
                CompraAlertaIn(refaccion_id=1, cantidad=5),
                Response(),
                Usuario(id=1, nombre="Admin"),
                db,
            )
        self.assertEqual(409, error.exception.status_code)

        refaccion.stock_actual = 1
        refaccion.proveedor_id = None
        db.get.return_value = refaccion
        with self.assertRaises(HTTPException) as error:
            crear_compra_desde_alerta(
                CompraAlertaIn(refaccion_id=1, cantidad=5),
                Response(),
                Usuario(id=1, nombre="Admin"),
                db,
            )
        self.assertEqual(400, error.exception.status_code)
        db.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
