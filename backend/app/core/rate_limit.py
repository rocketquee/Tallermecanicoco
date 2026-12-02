"""Rate limiting simple en memoria para endpoints sensibles (login, etc.).

Diseñado para funcionar en un solo proceso (Render free tier). Para escalar
a múltiples workers, migrar a Redis con `slowapi` o similar.
"""

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Tuple

from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware


@dataclass
class _VentanaDeslizante:
    """Almacena timestamps de peticiones por clave (IP o usuario)."""
    timestamps: list[float] = field(default_factory=list)

    def agregar(self, ahora: float) -> None:
        self.timestamps.append(ahora)

    def contar_en_ventana(self, ahora: float, ventana_seg: int) -> int:
        """Cuenta peticiones en la ventana deslizante."""
        limite = ahora - ventana_seg
        # Mantener solo timestamps dentro de la ventana (limpiar viejos)
        self.timestamps = [t for t in self.timestamps if t > limite]
        return len(self.timestamps)


class RateLimiterMemoria:
    """
    Rate limiter en memoria con ventana deslizante.

    - `max_peticiones`: máximo de peticiones permitidas por ventana
    - `ventana_seg`: ventana en segundos
    - `clave_extra`: función opcional para extraer clave adicional (ej. user_id)
    """

    def __init__(
        self,
        max_peticiones: int = 5,
        ventana_seg: int = 15 * 60,  # 15 minutos
    ):
        self.max_peticiones = max_peticiones
        self.ventana_seg = ventana_seg
        self._datos: Dict[str, _VentanaDeslizante] = defaultdict(_VentanaDeslizante)

    def _clave(self, request: Request, extra: str | None = None) -> str:
        """Genera clave única: IP + extra opcional (ej. email)."""
        # Obtener IP real considerando proxies (Render usa X-Forwarded-For)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            ip = request.client.host if request.client else "unknown"
        return f"{ip}:{extra}" if extra else ip

    def verificar(self, request: Request, extra: str | None = None) -> Tuple[bool, int]:
        """
        Verifica si la petición pasa el rate limit.

        Returns:
            (permitido, restantes): True si pasa, False si bloqueado + peticiones restantes
        """
        ahora = time.time()
        clave = self._clave(request, extra)
        ventana = self._datos[clave]
        ventana.agregar(ahora)
        usadas = ventana.contar_en_ventana(ahora, self.ventana_seg)
        restantes = max(0, self.max_peticiones - usadas)
        return usadas <= self.max_peticiones, restantes

    def limpiar_expirados(self) -> int:
        """Limpia entradas antiguas (llamar periódicamente)."""
        ahora = time.time()
        limite = ahora - self.ventana_seg
        eliminadas = 0
        for clave in list(self._datos.keys()):
            ventana = self._datos[clave]
            ventana.timestamps = [t for t in ventana.timestamps if t > limite]
            if not ventana.timestamps:
                del self._datos[clave]
                eliminadas += 1
        return eliminadas


# Instancia global para login (5 intentos / 15 min)
login_limiter = RateLimiterMemoria(max_peticiones=5, ventana_seg=15 * 60)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware genérico para aplicar rate limiting a rutas específicas."""

    def __init__(self, app, limiter: RateLimiterMemoria, rutas: list[str]):
        super().__init__(app)
        self.limiter = limiter
        self.rutas = set(rutas)

    async def dispatch(self, request: Request, call_next):
        # Solo aplicar a rutas configuradas
        if request.url.path not in self.rutas:
            return await call_next(request)

        # Para login, la clave extra es el email (del body JSON o form)
        extra = None
        if request.url.path in ("/api/v1/login", "/api/v1/login/token"):
            try:
                if request.method == "POST":
                    # Leer body para extraer email
                    body = await request.body()
                    if body:
                        import json
                        datos = json.loads(body) if request.headers.get("content-type", "").startswith("application/json") else {}
                        email = datos.get("correo") or datos.get("username")
                        if email:
                            extra = email.strip().lower()
            except Exception:
                pass  # Si falla parseo, solo usar IP

        permitidas, restantes = self.limiter.verificar(request, extra)
        if not permitidas:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Demasiados intentos de login. "
                    f"Intente de nuevo en {self.limiter.ventana_seg // 60} minutos."
                ),
                headers={
                    "Retry-After": str(self.limiter.ventana_seg),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Limit": str(self.limiter.max_peticiones),
                },
            )

        # Agregar headers informativos
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.limiter.max_peticiones)
        response.headers["X-RateLimit-Remaining"] = str(restantes)
        return response