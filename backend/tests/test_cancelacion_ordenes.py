"""Pruebas de cancelación de órdenes con motivo y auditoría (ORD-11)."""

import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.models import Bitacora, HistorialEtapa, OrdenServicio, Usuario
from app.routers.ordenes import cancelar_orden
from app.schemas.ordenes import CancelacionOrdenIn


def resultado(orden: OrdenServicio) -> Mock:
    salida = Mock()
    salida.first.return_value = orden
    return salida


class CancelacionOrdenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.orden = OrdenServicio(
            id=1,
            estado="Reparacion",
            activo=True,
            motivo_cancelacion=None,
        )
        self.admin = Usuario(id=1, nombre="Administrador", rol="Administrador")
        self.payload = CancelacionOrdenIn(motivo="El cliente canceló el servicio")

    def test_cancela_sin_borrar_y_registra_historial_y_bitacora(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        esperado = object()

        with patch("app.routers.ordenes.orden_visible", return_value=esperado):
            salida = cancelar_orden(1, self.payload, self.admin, db)

        self.assertIs(esperado, salida)
        self.assertEqual("Cancelado", self.orden.estado)
        self.assertEqual(self.payload.motivo, self.orden.motivo_cancelacion)
        self.assertTrue(self.orden.activo)

        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        historial = next(x for x in agregados if isinstance(x, HistorialEtapa))
        self.assertEqual("Reparacion", historial.etapa_anterior)
        self.assertEqual("Cancelado", historial.etapa_nueva)
        self.assertEqual(self.admin.id, historial.usuario_id)
        bitacora = next(x for x in agregados if isinstance(x, Bitacora))
        self.assertEqual("Cancelacion", bitacora.accion)
        self.assertIn(self.payload.motivo, bitacora.detalle)
        db.commit.assert_called_once_with()
        db.rollback.assert_not_called()

    def test_no_permite_cancelar_una_orden_finalizada(self) -> None:
        for estado in ("Entregado", "Cancelado"):
            with self.subTest(estado=estado):
                self.orden.estado = estado
                db = Mock()
                db.scalars.return_value = resultado(self.orden)

                with self.assertRaises(HTTPException) as error:
                    cancelar_orden(1, self.payload, self.admin, db)

                self.assertEqual(409, error.exception.status_code)
                db.add.assert_not_called()
                db.commit.assert_not_called()

    def test_error_de_base_de_datos_hace_rollback(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        db.commit.side_effect = SQLAlchemyError("falla simulada")

        with self.assertRaises(HTTPException) as error:
            cancelar_orden(1, self.payload, self.admin, db)

        self.assertEqual(500, error.exception.status_code)
        db.rollback.assert_called_once_with()

    def test_el_motivo_no_puede_quedar_vacio(self) -> None:
        for motivo in ("", "   ", "x"):
            with self.subTest(motivo=motivo):
                with self.assertRaises(ValidationError):
                    CancelacionOrdenIn(motivo=motivo)


if __name__ == "__main__":
    unittest.main()
