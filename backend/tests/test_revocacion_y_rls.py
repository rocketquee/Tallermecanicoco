"""Pruebas de revocación JWT y configuración RLS por petición."""

import unittest
from unittest.mock import Mock

from fastapi import HTTPException

from app.core.deps import get_current_user
from app.core.security import crear_token_acceso, decodificar_token
from app.models import TokenRevocado, Usuario
from app.routers.auth import cerrar_sesion


class RevocacionJwtTest(unittest.TestCase):
    def setUp(self) -> None:
        self.usuario = Usuario(
            id=1,
            nombre="Usuario",
            correo="usuario@example.com",
            rol="Recepcion",
            mecanico_id=9,
            activo=True,
        )
        self.token, _ = crear_token_acceso(
            usuario_id=1,
            correo=self.usuario.correo,
            rol=self.usuario.rol,
        )

    def test_token_nuevo_incluye_jti(self) -> None:
        payload = decodificar_token(self.token)

        self.assertIn("jti", payload)
        self.assertEqual(32, len(payload["jti"]))

    def test_configura_rol_y_mecanico_en_rls(self) -> None:
        db = Mock()
        db.scalar.return_value = None
        db.get.return_value = self.usuario

        actual = get_current_user(self.token, db)

        self.assertIs(self.usuario, actual)
        llamada = db.execute.call_args.args[0].text
        self.assertIn("app.rol", llamada)
        self.assertIn("app.mecanico_id", llamada)
        self.assertEqual(
            {"rol": "Recepcion", "mecanico_id": "9"},
            db.execute.call_args.args[1],
        )

    def test_logout_revoca_y_el_token_deja_de_servir(self) -> None:
        db = Mock()
        db.scalar.return_value = None
        db.get.return_value = self.usuario

        cerrar_sesion(self.token, self.usuario, db)

        revocado = next(
            llamada.args[0]
            for llamada in db.add.call_args_list
            if isinstance(llamada.args[0], TokenRevocado)
        )
        self.assertEqual(decodificar_token(self.token)["jti"], revocado.jti)
        self.assertEqual(self.usuario.id, revocado.usuario_id)
        db.commit.assert_called_once_with()

        db.scalar.return_value = revocado.jti
        with self.assertRaises(HTTPException) as error:
            get_current_user(self.token, db)
        self.assertEqual(401, error.exception.status_code)


if __name__ == "__main__":
    unittest.main()
