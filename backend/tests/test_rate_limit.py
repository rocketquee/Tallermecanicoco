"""Pruebas unitarias del limitador en memoria, sin reloj ni red reales."""

import unittest
from unittest.mock import Mock, patch

from app.core.rate_limit import RateLimiterMemoria


def peticion(ip: str = "127.0.0.1") -> Mock:
    request = Mock()
    request.headers = {}
    request.client.host = ip
    return request


class RateLimitTest(unittest.TestCase):
    def test_permite_el_limite_y_bloquea_la_siguiente_peticion(self) -> None:
        limiter = RateLimiterMemoria(max_peticiones=2, ventana_seg=60)
        request = peticion()

        self.assertTrue(limiter.verificar(request, "cuenta@example.com")[0])
        self.assertTrue(limiter.verificar(request, "cuenta@example.com")[0])
        permitida, restantes = limiter.verificar(request, "cuenta@example.com")

        self.assertFalse(permitida)
        self.assertEqual(0, restantes)

    def test_la_ip_y_el_correo_tienen_ventanas_independientes(self) -> None:
        limiter = RateLimiterMemoria(max_peticiones=1, ventana_seg=60)
        request = peticion()
        self.assertTrue(limiter.verificar(request, "uno@example.com")[0])

        self.assertFalse(limiter.verificar(request, "uno@example.com")[0])
        self.assertTrue(limiter.verificar(request, "dos@example.com")[0])
        self.assertTrue(limiter.verificar(peticion("127.0.0.2"), "uno@example.com")[0])

    @patch("app.core.rate_limit.time.time")
    def test_la_ventana_expira_y_limpia_los_registros_antiguos(self, reloj: Mock) -> None:
        limiter = RateLimiterMemoria(max_peticiones=1, ventana_seg=60)
        request = peticion()
        reloj.return_value = 1000.0
        self.assertTrue(limiter.verificar(request)[0])
        self.assertFalse(limiter.verificar(request)[0])

        reloj.return_value = 1061.0
        self.assertTrue(limiter.verificar(request)[0])
        self.assertEqual(1, len(limiter._datos))

        reloj.return_value = 2000.0
        self.assertEqual(1, limiter.limpiar_expirados())
        self.assertEqual(0, len(limiter._datos))


if __name__ == "__main__":
    unittest.main()
