"""Pruebas unitarias de contraseñas y JWT (SEG-01 y SEG-15)."""

from datetime import datetime, timedelta, timezone
import unittest

import jwt

from app.core.config import settings
from app.core.security import (
    TokenInvalido,
    crear_token_acceso,
    decodificar_token,
    hash_password,
    verify_password,
)


class PasswordsTest(unittest.TestCase):
    def test_hash_verifica_la_password_correcta_y_rechaza_la_incorrecta(self) -> None:
        guardado = hash_password("Clave-de-prueba-8!")

        self.assertTrue(guardado.startswith("scrypt$"))
        self.assertNotIn("Clave-de-prueba-8!", guardado)
        self.assertTrue(verify_password("Clave-de-prueba-8!", guardado))
        self.assertFalse(verify_password("otra-clave", guardado))

    def test_cada_hash_usa_un_salt_diferente(self) -> None:
        self.assertNotEqual(hash_password("misma-clave"), hash_password("misma-clave"))

    def test_un_hash_malformado_no_lanza_excepciones(self) -> None:
        for guardado in ("", "texto-plano", "scrypt$datos$incompletos"):
            with self.subTest(guardado=guardado):
                self.assertFalse(verify_password("clave", guardado))


class JwtTest(unittest.TestCase):
    def test_emite_y_decodifica_un_token_de_acceso(self) -> None:
        token, vigencia = crear_token_acceso(
            usuario_id=7, correo="prueba@example.com", rol="Recepcion"
        )

        payload = decodificar_token(token)
        self.assertEqual("7", payload["sub"])
        self.assertEqual("prueba@example.com", payload["correo"])
        self.assertEqual("Recepcion", payload["rol"])
        self.assertEqual("access", payload["tipo"])
        self.assertEqual(
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            vigencia,
        )

    def test_rechaza_un_token_expirado(self) -> None:
        ahora = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": "7",
                "tipo": "access",
                "iat": ahora - timedelta(hours=2),
                "exp": ahora - timedelta(hours=1),
            },
            settings.JWT_SECRET_KEY.get_secret_value(),
            algorithm=settings.JWT_ALGORITHM,
        )

        with self.assertRaises(TokenInvalido):
            decodificar_token(token)

    def test_rechaza_un_token_que_no_sea_de_acceso(self) -> None:
        token = jwt.encode(
            {
                "sub": "7",
                "tipo": "refresh",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            },
            settings.JWT_SECRET_KEY.get_secret_value(),
            algorithm=settings.JWT_ALGORITHM,
        )

        with self.assertRaises(TokenInvalido):
            decodificar_token(token)

    def test_rechaza_una_firma_incorrecta(self) -> None:
        token = jwt.encode(
            {
                "sub": "7",
                "tipo": "access",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            },
            "otra-clave-que-no-es-la-del-servidor",
            algorithm=settings.JWT_ALGORITHM,
        )

        with self.assertRaises(TokenInvalido):
            decodificar_token(token)


if __name__ == "__main__":
    unittest.main()
