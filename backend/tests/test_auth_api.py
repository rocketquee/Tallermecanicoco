"""Contrato HTTP de autenticación con la base de datos simulada.

Estas pruebas no necesitan PostgreSQL: sustituyen ``get_db`` por una sesión
controlada y ejercitan los endpoints reales de FastAPI.
"""

import unittest
from unittest.mock import Mock

from fastapi.testclient import TestClient

from app.core.database import get_db
from app.core.rate_limit import login_limiter
from app.core.security import crear_token_acceso, hash_password
from app.main import app
from app.models import Usuario


class AuthApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.password = "Clave-Bloque-8!"
        cls.password_hash = hash_password(cls.password)

    def setUp(self) -> None:
        self.usuario = Usuario(
            id=7,
            nombre="Usuario de pruebas",
            correo="prueba@example.com",
            password_hash=self.password_hash,
            rol="Recepcion",
            activo=True,
        )
        self.db = Mock()
        self.db.scalar.side_effect = lambda consulta: (
            None if "jti" in str(consulta) else self.usuario
        )
        self.db.get.return_value = self.usuario
        app.dependency_overrides[get_db] = lambda: self.db
        login_limiter._datos.clear()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()

    def test_login_correcto_devuelve_token_sin_exponer_el_hash(self) -> None:
        respuesta = self.client.post(
            "/api/v1/login",
            json={"correo": " PRUEBA@example.com ", "password": self.password},
        )

        self.assertEqual(200, respuesta.status_code, respuesta.text)
        datos = respuesta.json()
        self.assertTrue(datos["access_token"])
        self.assertEqual("bearer", datos["token_type"])
        self.assertEqual(self.usuario.id, datos["usuario"]["id"])
        self.assertNotIn("password_hash", datos["usuario"])
        self.assertNotIn(self.password_hash, respuesta.text)

    def test_password_incorrecta_devuelve_401_generico(self) -> None:
        respuesta = self.client.post(
            "/api/v1/login",
            json={"correo": self.usuario.correo, "password": "incorrecta"},
        )

        self.assertEqual(401, respuesta.status_code)
        self.assertEqual("Correo o contraseña incorrectos", respuesta.json()["detail"])

    def test_correo_desconocido_devuelve_el_mismo_401(self) -> None:
        self.db.scalar.side_effect = lambda consulta: None

        respuesta = self.client.post(
            "/api/v1/login",
            json={"correo": "desconocido@example.com", "password": "incorrecta"},
        )

        self.assertEqual(401, respuesta.status_code)
        self.assertEqual("Correo o contraseña incorrectos", respuesta.json()["detail"])

    def test_usuario_inactivo_no_puede_iniciar_sesion(self) -> None:
        self.usuario.activo = False

        respuesta = self.client.post(
            "/api/v1/login",
            json={"correo": self.usuario.correo, "password": self.password},
        )

        self.assertEqual(403, respuesta.status_code)
        self.assertIn("dada de baja", respuesta.json()["detail"])

    def test_login_me_acepta_un_token_de_un_usuario_vigente(self) -> None:
        token, _ = crear_token_acceso(
            usuario_id=self.usuario.id,
            correo=self.usuario.correo,
            rol=self.usuario.rol,
        )

        respuesta = self.client.get(
            "/api/v1/login/me", headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(200, respuesta.status_code, respuesta.text)
        self.assertEqual(self.usuario.correo, respuesta.json()["correo"])
        self.db.get.assert_called_once_with(Usuario, self.usuario.id)

    def test_login_me_rechaza_un_token_invalido(self) -> None:
        respuesta = self.client.get(
            "/api/v1/login/me", headers={"Authorization": "Bearer token-invalido"}
        )

        self.assertEqual(401, respuesta.status_code)
        self.db.get.assert_not_called()

    def test_login_me_rechaza_un_usuario_desactivado_aunque_el_token_siga_vivo(self) -> None:
        token, _ = crear_token_acceso(
            usuario_id=self.usuario.id,
            correo=self.usuario.correo,
            rol=self.usuario.rol,
        )
        self.usuario.activo = False

        respuesta = self.client.get(
            "/api/v1/login/me", headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(401, respuesta.status_code)


if __name__ == "__main__":
    unittest.main()
