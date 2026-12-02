"""Pruebas sin BD para cobranza, saldos y autorizaciones por monto."""

from datetime import datetime
from decimal import Decimal
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException, Response
from sqlalchemy.exc import SQLAlchemyError

from app.models import (
    Autorizacion,
    Bitacora,
    Cliente,
    OrdenServicio,
    Pago,
    Usuario,
    Vehiculo,
)
from app.routers.autorizaciones import _estado_solicitud, resolver_autorizacion
from app.routers.pagos import registrar_pago
from app.schemas.autorizaciones import AutorizacionResolverIn
from app.schemas.pagos import PagoCreateIn
from app.services.finanzas import SaldoOrden, saldos_por_orden


def resultado(valor) -> Mock:
    salida = Mock()
    salida.first.return_value = valor
    return salida


def saldo(total: str, pagado: str, numero: int = 0) -> SaldoOrden:
    return SaldoOrden(
        total=Decimal(total),
        pagado=Decimal(pagado),
        numero_pagos=numero,
        ultimo_pago=None,
    )


class SaldoOrdenTest(unittest.TestCase):
    def test_el_saldo_nunca_es_negativo_y_marca_liquidado(self) -> None:
        resultado_saldo = saldo("1000.00", "1200.00", 2)

        self.assertEqual(Decimal("0.00"), resultado_saldo.saldo)
        self.assertTrue(resultado_saldo.liquidado)

    def test_agrega_pagos_y_devuelve_ceros_para_ordenes_sin_movimientos(self) -> None:
        fecha = datetime(2026, 12, 1, 12, 0)
        ordenes = [
            OrdenServicio(id=1, total=Decimal("1000.00")),
            OrdenServicio(id=2, total=Decimal("500.00")),
        ]
        consulta = Mock()
        consulta.all.return_value = [(1, Decimal("250.00"), 2, fecha)]
        db = Mock()
        db.execute.return_value = consulta

        saldos = saldos_por_orden(db, ordenes)

        self.assertEqual(Decimal("250.00"), saldos[1].pagado)
        self.assertEqual(2, saldos[1].numero_pagos)
        self.assertEqual(fecha, saldos[1].ultimo_pago)
        self.assertEqual(Decimal("750.00"), saldos[1].saldo)
        self.assertEqual(Decimal("0.00"), saldos[2].pagado)
        self.assertEqual(Decimal("500.00"), saldos[2].saldo)
        self.assertEqual({}, saldos_por_orden(db, []))
        db.execute.assert_called_once()


class RegistrarPagoTest(unittest.TestCase):
    def setUp(self) -> None:
        self.orden = OrdenServicio(
            id=1,
            cliente=Cliente(id=1, nombre="Cliente", permite_pagos_parciales=True),
            total=Decimal("1000.00"),
            estado="Reparacion",
            activo=True,
        )
        self.admin = Usuario(id=1, nombre="Administrador", rol="Administrador")
        self.response = Response()

    def test_registra_parcialidad_bitacora_y_saldo_restante(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        fecha = datetime(2026, 12, 1, 12, 0)

        def asignar_id() -> None:
            pago = db.add.call_args_list[0].args[0]
            pago.id = 9
            pago.created_at = fecha

        db.flush.side_effect = asignar_id
        payload = PagoCreateIn(
            orden_id=1,
            tipo="Parcialidad",
            monto=Decimal("200.00"),
            metodo_pago="Transferencia",
            referencia="FOLIO-9",
        )

        with patch(
            "app.routers.pagos.saldo_de_orden",
            side_effect=[saldo("1000.00", "200.00", 1), saldo("1000.00", "400.00", 2)],
        ):
            salida = registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(9, salida.pago.id)
        self.assertEqual(Decimal("200.00"), salida.pago.monto)
        self.assertEqual(Decimal("600.00"), salida.resumen.saldo)
        self.assertEqual("/api/v1/pagos/orden/1", self.response.headers["Location"])
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, Pago) for x in agregados))
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()
        db.rollback.assert_not_called()

    def test_rechaza_un_sobrepago_antes_de_escribir(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        payload = PagoCreateIn(
            orden_id=1, tipo="Parcialidad", monto=Decimal("900.00")
        )

        with patch("app.routers.pagos.saldo_de_orden", return_value=saldo("1000.00", "200.00", 1)):
            with self.assertRaises(HTTPException) as error:
                registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("supera el saldo", error.exception.detail)
        db.add.assert_not_called()
        db.commit.assert_not_called()

    def test_anticipo_solo_es_valido_en_el_primer_cobro(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        payload = PagoCreateIn(
            orden_id=1, tipo="Anticipo", monto=Decimal("100.00")
        )

        with patch("app.routers.pagos.saldo_de_orden", return_value=saldo("1000.00", "200.00", 1)):
            with self.assertRaises(HTTPException) as error:
                registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("primer cobro", error.exception.detail)
        db.add.assert_not_called()

    def test_liquidacion_debe_cubrir_exactamente_el_saldo(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        payload = PagoCreateIn(
            orden_id=1, tipo="Liquidacion", monto=Decimal("100.00")
        )

        with patch("app.routers.pagos.saldo_de_orden", return_value=saldo("1000.00", "200.00", 1)):
            with self.assertRaises(HTTPException) as error:
                registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("saldo completo", error.exception.detail)
        db.add.assert_not_called()

    def test_error_al_confirmar_un_pago_hace_rollback(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        db.commit.side_effect = SQLAlchemyError("falla simulada")
        payload = PagoCreateIn(
            orden_id=1, tipo="Anticipo", monto=Decimal("100.00")
        )

        with patch("app.routers.pagos.saldo_de_orden", return_value=saldo("1000.00", "0.00", 0)):
            with self.assertRaises(HTTPException) as error:
                registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(500, error.exception.status_code)
        db.rollback.assert_called_once_with()


class AutorizacionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.orden = OrdenServicio(
            id=1,
            cliente=Cliente(id=1, nombre="Cliente"),
            vehiculo=Vehiculo(
                id=1, placas="ABC-001", marca="Porsche", modelo="911", anio=2026
            ),
            total=Decimal("300000.00"),
            estado="Reparacion",
            requiere_autorizacion=True,
            activo=True,
        )
        self.admin = Usuario(id=1, nombre="Administrador", rol="Administrador")

    def test_deriva_pendiente_aprobada_y_rechazada(self) -> None:
        pendiente = Autorizacion(aprobado=False, fecha_aprobacion=None)
        aprobada = Autorizacion(aprobado=True, fecha_aprobacion=datetime.now())
        rechazada = Autorizacion(aprobado=False, fecha_aprobacion=datetime.now())

        self.assertEqual("Pendiente", _estado_solicitud(None))
        self.assertEqual("Pendiente", _estado_solicitud(pendiente))
        self.assertEqual("Aprobada", _estado_solicitud(aprobada))
        self.assertEqual("Rechazada", _estado_solicitud(rechazada))

    def resolver(self, aprobado: bool):
        db = Mock()
        db.scalars.side_effect = [resultado(self.orden), resultado(None)]

        def asignar_id() -> None:
            autorizacion = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Autorizacion)
            )
            autorizacion.id = 4
            autorizacion.created_at = datetime(2026, 12, 1, 12, 0)

        db.flush.side_effect = asignar_id
        payload = AutorizacionResolverIn(aprobado=aprobado, motivo="Revisión completa")
        with patch(
            "app.routers.autorizaciones.saldo_de_orden",
            return_value=saldo("300000.00", "0.00", 0),
        ):
            salida = resolver_autorizacion(1, payload, self.admin, db)
        return salida, db

    def test_aprobar_apaga_el_bloqueo_y_deja_bitacora(self) -> None:
        salida, db = self.resolver(True)

        self.assertEqual("Aprobada", salida.estado)
        self.assertEqual("Monto_Alto", salida.tipo)
        self.assertFalse(self.orden.requiere_autorizacion)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, Autorizacion) for x in agregados))
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()

    def test_rechazar_conserva_el_bloqueo(self) -> None:
        salida, db = self.resolver(False)

        self.assertEqual("Rechazada", salida.estado)
        self.assertTrue(self.orden.requiere_autorizacion)
        db.commit.assert_called_once_with()

    def test_no_permite_resolver_dos_veces_la_misma_solicitud(self) -> None:
        existente = Autorizacion(
            id=4,
            aprobado=True,
            aprobado_por="Otro administrador",
            monto_orden=Decimal("300000.00"),
            fecha_aprobacion=datetime.now(),
        )
        db = Mock()
        db.scalars.side_effect = [resultado(self.orden), resultado(existente)]

        with self.assertRaises(HTTPException) as error:
            resolver_autorizacion(
                1, AutorizacionResolverIn(aprobado=True), self.admin, db
            )

        self.assertEqual(409, error.exception.status_code)
        db.commit.assert_not_called()

    def test_el_total_exactamente_en_el_umbral_no_exige_autorizacion(self) -> None:
        self.orden.total = Decimal("250000.00")
        self.orden.requiere_autorizacion = False
        db = Mock()
        db.scalars.return_value = resultado(self.orden)

        with self.assertRaises(HTTPException) as error:
            resolver_autorizacion(
                1, AutorizacionResolverIn(aprobado=True), self.admin, db
            )

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("no requiere autorizacion", error.exception.detail)
        db.add.assert_not_called()
        db.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
