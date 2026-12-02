"""Pruebas de anticipo mínimo, pagos parciales y reautorización."""

from datetime import datetime
from decimal import Decimal
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException, Response

from app.models import (
    Autorizacion,
    Cliente,
    OrdenServicio,
    Pago,
    Usuario,
    Vehiculo,
)
from app.routers.autorizaciones import resolver_autorizacion
from app.routers.ordenes import _evaluar_reautorizacion, registrar_avance
from app.routers.pagos import registrar_pago
from app.schemas.autorizaciones import AutorizacionResolverIn
from app.schemas.ordenes import AvanceMecanicoIn
from app.schemas.pagos import PagoCreateIn
from app.services.finanzas import SaldoOrden


def resultado(valor) -> Mock:
    salida = Mock()
    salida.first.return_value = valor
    return salida


def saldo(total: str, pagado: str, numero: int) -> SaldoOrden:
    return SaldoOrden(
        total=Decimal(total),
        pagado=Decimal(pagado),
        numero_pagos=numero,
        ultimo_pago=None,
    )


class AnticipoYParcialidadesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.admin = Usuario(id=1, nombre="Admin", rol="Administrador")
        self.response = Response()

    def test_piezas_caras_exige_anticipo_minimo_del_50(self) -> None:
        orden = OrdenServicio(
            id=1,
            cliente=Cliente(id=1, permite_pagos_parciales=True),
            total_piezas=Decimal("30000.00"),
            total=Decimal("60000.00"),
            activo=True,
            estado="Reparacion",
        )
        db = Mock()
        db.scalars.return_value = resultado(orden)
        db.scalar.return_value = "25000"
        payload = PagoCreateIn(
            orden_id=1,
            tipo="Anticipo",
            monto=Decimal("14999.00"),
        )

        with patch("app.routers.pagos.saldo_de_orden", return_value=saldo("60000.00", "0.00", 0)):
            with self.assertRaises(HTTPException) as error:
                registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("15000.00", error.exception.detail)
        db.add.assert_not_called()

    def test_parcialidad_requiere_cliente_autorizado(self) -> None:
        orden = OrdenServicio(
            id=1,
            cliente=Cliente(id=1, permite_pagos_parciales=False),
            total_piezas=Decimal("0.00"),
            total=Decimal("1000.00"),
            activo=True,
            estado="Reparacion",
        )
        db = Mock()
        db.scalars.return_value = resultado(orden)
        payload = PagoCreateIn(
            orden_id=1,
            tipo="Parcialidad",
            monto=Decimal("100.00"),
        )

        with patch("app.routers.pagos.saldo_de_orden", return_value=saldo("1000.00", "200.00", 1)):
            with self.assertRaises(HTTPException) as error:
                registrar_pago(payload, self.response, self.admin, db)

        self.assertEqual(400, error.exception.status_code)
        self.assertIn("no está autorizado", error.exception.detail)
        db.add.assert_not_called()

    def test_anticipo_exacto_del_50_es_valido(self) -> None:
        orden = OrdenServicio(
            id=1,
            cliente=Cliente(id=1, permite_pagos_parciales=True),
            total_piezas=Decimal("30000.00"),
            total=Decimal("60000.00"),
            activo=True,
            estado="Reparacion",
        )
        db = Mock()
        db.scalars.return_value = resultado(orden)
        db.scalar.return_value = "25000"

        def asignar_id() -> None:
            pago = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Pago)
            )
            pago.id = 8
            pago.created_at = datetime(2026, 12, 1, 12, 0)

        db.flush.side_effect = asignar_id
        with patch(
            "app.routers.pagos.saldo_de_orden",
            side_effect=[saldo("60000.00", "0.00", 0), saldo("60000.00", "15000.00", 1)],
        ):
            salida = registrar_pago(
                PagoCreateIn(
                    orden_id=1,
                    tipo="Anticipo",
                    monto=Decimal("15000.00"),
                ),
                self.response,
                self.admin,
                db,
            )

        self.assertEqual(Decimal("15000.00"), salida.pago.monto)
        db.commit.assert_called_once_with()


class ReautorizacionTest(unittest.TestCase):
    def test_evalua_tolerancia_y_congela_solo_al_superarla(self) -> None:
        aprobada = Autorizacion(
            tipo="Monto_Alto",
            monto_orden=Decimal("300000.00"),
            aprobado=True,
            activo=True,
        )
        orden = OrdenServicio(id=1, requiere_autorizacion=False)
        db = Mock()
        db.scalars.return_value = resultado(aprobada)
        db.scalar.return_value = "5"

        orden.total = Decimal("310000.00")
        _evaluar_reautorizacion(db, orden)
        self.assertFalse(orden.requiere_autorizacion)

        orden.total = Decimal("320000.00")
        _evaluar_reautorizacion(db, orden)
        self.assertTrue(orden.requiere_autorizacion)

    def test_avance_queda_bloqueado_mientras_requiere_autorizacion(self) -> None:
        orden = OrdenServicio(
            id=1,
            estado="Reparacion",
            activo=True,
            requiere_autorizacion=True,
        )
        db = Mock()
        db.scalars.return_value = resultado(orden)

        with self.assertRaises(HTTPException) as error:
            registrar_avance(
                1,
                AvanceMecanicoIn(diagnostico="Intento de trabajo"),
                Usuario(id=1, rol="Administrador", mecanico_id=1),
                db,
            )

        self.assertEqual(409, error.exception.status_code)
        db.add.assert_not_called()
        db.commit.assert_not_called()

    def test_permite_resolver_una_reautorizacion_por_aumento(self) -> None:
        orden = OrdenServicio(
            id=1,
            cliente=Cliente(id=1, nombre="Cliente"),
            vehiculo=Vehiculo(id=1, placas="ABC", marca="Porsche", modelo="911", anio=2026),
            total=Decimal("320000.00"),
            estado="Reparacion",
            requiere_autorizacion=True,
            activo=True,
        )
        anterior = Autorizacion(
            id=1,
            tipo="Monto_Alto",
            monto_orden=Decimal("300000.00"),
            aprobado=True,
            fecha_aprobacion=datetime.now(),
        )
        db = Mock()
        db.scalars.side_effect = [resultado(orden), resultado(anterior)]
        db.scalar.return_value = "5"

        def asignar_id() -> None:
            nueva = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Autorizacion)
            )
            nueva.id = 2
            nueva.created_at = datetime(2026, 12, 1, 12, 0)

        db.flush.side_effect = asignar_id
        with patch(
            "app.routers.autorizaciones.saldo_de_orden",
            return_value=saldo("320000.00", "0.00", 0),
        ):
            salida = resolver_autorizacion(
                1,
                AutorizacionResolverIn(aprobado=True),
                Usuario(id=1, nombre="Admin"),
                db,
            )

        self.assertEqual("Reautorizacion", salida.tipo)
        self.assertEqual(2, salida.autorizacion_id)
        self.assertFalse(orden.requiere_autorizacion)
        db.commit.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
