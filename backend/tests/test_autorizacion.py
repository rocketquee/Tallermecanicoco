"""Pruebas de autorización por rol y recarga del usuario desde la BD."""

import unittest
from unittest.mock import Mock

from fastapi import HTTPException

from app.core.deps import get_current_user, requiere_roles
from app.core.security import crear_token_acceso
from app.models import Usuario


class AutorizacionTest(unittest.TestCase):
    def test_permite_un_rol_autorizado(self) -> None:
        usuario = Usuario(id=1, rol="Administrador", activo=True)

        resultado = requiere_roles("Administrador")(usuario)

        self.assertIs(usuario, resultado)

    def test_rechaza_un_rol_no_autorizado_con_403(self) -> None:
        usuario = Usuario(id=2, rol="Mecanico", activo=True)

        with self.assertRaises(HTTPException) as error:
            requiere_roles("Administrador")(usuario)

        self.assertEqual(403, error.exception.status_code)

    def test_el_rol_actual_de_la_bd_prevalece_sobre_el_rol_del_token(self) -> None:
        token, _ = crear_token_acceso(
            usuario_id=3,
            correo="cambio-rol@example.com",
            rol="Administrador",
        )
        usuario = Usuario(
            id=3,
            correo="cambio-rol@example.com",
            rol="Mecanico",
            activo=True,
        )
        db = Mock()
        db.scalar.return_value = None
        db.get.return_value = usuario

        actual = get_current_user(token=token, db=db)

        self.assertEqual("Mecanico", actual.rol)
        with self.assertRaises(HTTPException) as error:
            requiere_roles("Administrador")(actual)
        self.assertEqual(403, error.exception.status_code)

    def test_un_usuario_inexistente_recibe_401(self) -> None:
        token, _ = crear_token_acceso(
            usuario_id=999,
            correo="inexistente@example.com",
            rol="Recepcion",
        )
        db = Mock()
        db.get.return_value = None

        with self.assertRaises(HTTPException) as error:
            get_current_user(token=token, db=db)

        self.assertEqual(401, error.exception.status_code)


if __name__ == "__main__":
    unittest.main()
