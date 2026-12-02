"""Pruebas de edición de falla y reasignación de mecánicos (ORD-09)."""

import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.models import Mecanico, OrdenMecanico, OrdenServicio, Usuario
from app.routers.ordenes import actualizar_orden
from app.schemas.ordenes import OrdenUpdateIn


def resultado(valor, *, coleccion: bool = False) -> Mock:
    salida = Mock()
    if coleccion:
        salida.all.return_value = valor
    else:
        salida.first.return_value = valor
    return salida


def orden_prueba() -> OrdenServicio:
    primero = Mecanico(id=1, nombre="Luis")
    segundo = Mecanico(id=2, nombre="Otro")
    return OrdenServicio(
        id=1,
        estado="Reparacion",
        activo=True,
        mecanico_id=1,
        falla_reportada="Falla anterior",
        asignaciones=[
            OrdenMecanico(mecanico_id=1, mecanico=primero, activo=True),
            OrdenMecanico(mecanico_id=2, mecanico=segundo, activo=True),
        ],
    )


class EdicionOrdenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.orden = orden_prueba()
        self.admin = Usuario(id=1, nombre="Administrador", rol="Administrador")

    def test_reemplaza_equipo_y_actualiza_falla_en_una_transaccion(self) -> None:
        tercero = Mecanico(id=3, nombre="Nuevo")
        primero = Mecanico(id=1, nombre="Luis")
        db = Mock()
        db.scalars.side_effect = [
            resultado(self.orden),
            resultado([tercero, primero], coleccion=True),
            resultado(self.orden),
        ]
        esperado = object()

        with patch("app.routers.ordenes.orden_detalle_visible", return_value=esperado):
            salida = actualizar_orden(
                1,
                OrdenUpdateIn(
                    falla_reportada="  Nueva falla  ",
                    mecanico_ids=[3, 1],
                ),
                self.admin,
                db,
            )

        self.assertIs(esperado, salida)
        self.assertEqual("Nueva falla", self.orden.falla_reportada)
        self.assertEqual(3, self.orden.mecanico_id)
        self.assertTrue(self.orden.asignaciones[0].activo)
        self.assertFalse(self.orden.asignaciones[1].activo)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        nueva = next(x for x in agregados if isinstance(x, OrdenMecanico))
        self.assertEqual(3, nueva.mecanico_id)
        self.assertTrue(nueva.activo)
        db.commit.assert_called_once_with()

    def test_permite_dejar_la_orden_sin_mecanicos(self) -> None:
        db = Mock()
        db.scalars.side_effect = [resultado(self.orden), resultado(self.orden)]

        with patch("app.routers.ordenes.orden_detalle_visible", return_value=object()):
            actualizar_orden(1, OrdenUpdateIn(mecanico_ids=[]), self.admin, db)

        self.assertIsNone(self.orden.mecanico_id)
        self.assertTrue(all(not asignacion.activo for asignacion in self.orden.asignaciones))
        db.commit.assert_called_once_with()

    def test_no_edita_una_orden_finalizada(self) -> None:
        self.orden.estado = "Entregado"
        db = Mock()
        db.scalars.return_value = resultado(self.orden)

        with self.assertRaises(HTTPException) as error:
            actualizar_orden(1, OrdenUpdateIn(falla_reportada="Nueva"), self.admin, db)

        self.assertEqual(409, error.exception.status_code)
        db.commit.assert_not_called()

    def test_error_al_confirmar_hace_rollback(self) -> None:
        db = Mock()
        db.scalars.return_value = resultado(self.orden)
        db.commit.side_effect = SQLAlchemyError("falla simulada")

        with self.assertRaises(HTTPException) as error:
            actualizar_orden(1, OrdenUpdateIn(falla_reportada="Nueva"), self.admin, db)

        self.assertEqual(500, error.exception.status_code)
        db.rollback.assert_called_once_with()

    def test_rechaza_duplicados_y_payload_vacio(self) -> None:
        with self.assertRaises(ValidationError):
            OrdenUpdateIn(mecanico_ids=[1, 1])
        with self.assertRaises(ValidationError):
            OrdenUpdateIn()


if __name__ == "__main__":
    unittest.main()
