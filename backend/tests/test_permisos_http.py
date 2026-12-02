"""Matriz HTTP de permisos para los módulos críticos, sin conexión a BD."""

import unittest
from unittest.mock import Mock

from fastapi.testclient import TestClient

from app.core.database import get_db
from app.core.security import crear_token_acceso
from app.main import app
from app.models import Usuario


class ResultadoVacio(list):
    """Resultado vacío compatible con iteración, ``all`` y ``first``."""

    def all(self) -> list:
        return []

    def first(self):
        return None


class PermisosHttpTest(unittest.TestCase):
    ROLES = ("Administrador", "Recepcion", "Mecanico")

    def setUp(self) -> None:
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()

    def consultar(self, ruta: str, rol: str):
        usuario = Usuario(
            id=7,
            nombre=f"Usuario {rol}",
            correo=f"{rol.lower()}@example.com",
            rol=rol,
            mecanico_id=7 if rol == "Mecanico" else None,
            activo=True,
        )
        db = Mock()
        db.scalar.return_value = None
        db.get.return_value = usuario
        db.scalars.return_value = ResultadoVacio()
        app.dependency_overrides[get_db] = lambda: db
        token, _ = crear_token_acceso(
            usuario_id=usuario.id, correo=usuario.correo, rol=usuario.rol
        )
        return self.client.get(
            ruta, headers={"Authorization": f"Bearer {token}"}
        )

    def comprobar_matriz(self, ruta: str, permitidos: set[str]) -> None:
        for rol in self.ROLES:
            with self.subTest(ruta=ruta, rol=rol):
                respuesta = self.consultar(ruta, rol)
                esperado = 200 if rol in permitidos else 403
                self.assertEqual(esperado, respuesta.status_code, respuesta.text)

    def test_una_ruta_protegida_sin_token_devuelve_401(self) -> None:
        respuesta = self.client.get("/api/v1/ordenes")

        self.assertEqual(401, respuesta.status_code)

    def test_ordenes_y_catalogos_permiten_los_tres_roles(self) -> None:
        for ruta in ("/api/v1/ordenes", "/api/v1/servicios", "/api/v1/refacciones"):
            self.comprobar_matriz(ruta, set(self.ROLES))

    def test_autorizaciones_y_citas_son_admin_y_recepcion(self) -> None:
        for ruta in ("/api/v1/autorizaciones", "/api/v1/citas"):
            self.comprobar_matriz(ruta, {"Administrador", "Recepcion"})

    def test_cobranza_es_exclusiva_de_admin(self) -> None:
        self.comprobar_matriz("/api/v1/pagos/cobranza", {"Administrador"})

    def test_usuarios_es_exclusivo_de_admin(self) -> None:
        self.comprobar_matriz("/api/v1/usuarios", {"Administrador"})


if __name__ == "__main__":
    unittest.main()
