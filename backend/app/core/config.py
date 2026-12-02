"""Configuracion central del backend de Apex Elite Motorsport.

Lee las variables del archivo .env y las expone como un objeto tipado.
Si una variable obligatoria falta o tiene un tipo invalido, la aplicacion
falla al arrancar en lugar de fallar a mitad de una peticion.
"""

import json
import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# E:\Tallermecanico\backend  (este archivo vive en backend\app\core\)
BASE_DIR = Path(__file__).resolve().parents[2]


def _limpiar_origen(bruto: str) -> str:
    """Normaliza un origen escrito a mano en CORS_ORIGINS.

    Acepta valores como ``https://app.vercel.app``, ``app.vercel.app``,
    ``"https://app.vercel.app/"`` o ``https://app.vercel.app/login`` y
    devuelve siempre ``esquema://host[:puerto]`` en minusculas y sin ruta.
    Un ``*`` suelto se conserva; un comodin dentro del host tambien
    (``https://*.vercel.app``). Devuelve "" si el valor no sirve.
    """
    origen = bruto.strip().strip("\"'").strip()
    if not origen:
        return ""
    if origen == "*":
        return "*"
    # Sin esquema se asume HTTPS: en produccion el frontend siempre lo usa.
    if "://" not in origen:
        origen = f"https://{origen}"
    try:
        partes = urlsplit(origen)
        esquema = partes.scheme.lower()
        host = (partes.hostname or "").lower()
        puerto = partes.port
    except ValueError:
        return ""
    if esquema not in ("http", "https") or not host:
        return ""
    if puerto and not (
        (esquema == "http" and puerto == 80)
        or (esquema == "https" and puerto == 443)
    ):
        return f"{esquema}://{host}:{puerto}"
    return f"{esquema}://{host}"


def _patron_a_regex(patron: str) -> str:
    """Convierte ``https://*.vercel.app`` en una regex anclada y segura."""
    return re.escape(patron).replace(r"\*", "[^/]+")


class Settings(BaseSettings):
    """Variables de entorno validadas con Pydantic v2."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Aplicacion ---
    APP_NAME: str = "Apex Elite Motorsport"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- CORS ---
    # Origenes del frontend autorizados a llamar a la API desde el navegador.
    # Acepta "*" (solo pruebas), una lista separada por coma, un arreglo JSON
    # o comodines para previews de Vercel:
    #   CORS_ORIGINS=https://apex-elite.vercel.app,https://*.vercel.app
    # Cada valor se normaliza (espacios, comillas, barra final, ruta y
    # mayusculas), asi que "apex-elite.vercel.app/" tambien es valido.
    CORS_ORIGINS: str = "*"
    # Regex adicional opcional para casos que el comodin no cubra. Se combina
    # con los comodines de CORS_ORIGINS; se evalua con fullmatch.
    CORS_ORIGIN_REGEX: str | None = None

    # --- Base de datos PostgreSQL (Aiven) ---
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: SecretStr = SecretStr("")
    DB_NAME: str = "autopulse_elite"
    # Driver de SQLAlchemy. psycopg2 se usa como "postgresql+psycopg2".
    DB_DRIVER: str = "psycopg2"
    # Aiven exige SSL: en la nube usa "require" (o "verify-full" con CA).
    # Localmente se puede dejar vacio para no forzar SSL.
    DB_SSLMODE: str = ""
    DB_ECHO: bool = False

    # --- Seguridad / JWT ---
    RLS_ENABLED: bool = True
    JWT_SECRET_KEY: SecretStr = SecretStr("cambiar-en-produccion")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # --- Finanzas (AUT-01) ---
    # Toda orden que supere este monto requiere autorizacion del Administrador
    # antes de continuar. Vive en la configuracion (no en el codigo del router)
    # para poder ajustarla por ambiente sin redesplegar.
    MONTO_AUTORIZACION: Decimal = Decimal("250000.00")

    # --- CFDI y PAC (DEMO por defecto; real solo con datos completos) ---
    CFDI_MODO_DEMO: bool = True
    CFDI_SERIE: str = "A"
    CFDI_EMISOR_RFC: str = ""
    CFDI_EMISOR_NOMBRE: str = ""
    CFDI_EMISOR_REGIMEN_FISCAL: str = ""
    CFDI_EMISOR_CODIGO_POSTAL: str = ""
    CFDI_EMISOR_LOGO: str = ""

    # --- Fotos de vehiculos (VEH-03, VEH-08) ---
    UPLOAD_DIR: Path = Path("storage/fotos")
    MAX_FOTO_MB: int = 10
    MAX_FOTOS_POR_VEHICULO: int = 30

    def _origenes_brutos(self) -> list[str]:
        """Parte CORS_ORIGINS aceptando coma o un arreglo JSON."""
        bruto = self.CORS_ORIGINS.strip()
        if not bruto:
            return ["*"]
        if bruto.startswith("[") and bruto.endswith("]"):
            try:
                datos = json.loads(bruto)
            except json.JSONDecodeError:
                datos = None
            if isinstance(datos, list):
                return [str(item) for item in datos]
        return bruto.split(",")

    @property
    def cors_origins(self) -> list[str]:
        """Origenes exactos permitidos, ya normalizados."""
        origenes: list[str] = []
        for bruto in self._origenes_brutos():
            origen = _limpiar_origen(bruto)
            if origen == "*":
                return ["*"]
            if not origen or "*" in origen:
                continue
            if origen not in origenes:
                origenes.append(origen)
        return origenes

    @property
    def cors_origin_regex(self) -> str | None:
        """Regex de comodines (``https://*.vercel.app``) y patrones extra."""
        patrones: list[str] = []
        for bruto in self._origenes_brutos():
            origen = _limpiar_origen(bruto)
            if origen and origen != "*" and "*" in origen:
                patrones.append(_patron_a_regex(origen))
        extra = (self.CORS_ORIGIN_REGEX or "").strip()
        if extra:
            patrones.append(extra)
        if not patrones:
            return None
        return "|".join(f"(?:{patron})" for patron in patrones)

    @property
    def upload_path(self) -> Path:
        """Ruta absoluta de las fotos, resuelta dentro de la carpeta backend."""
        if self.UPLOAD_DIR.is_absolute():
            return self.UPLOAD_DIR
        return (BASE_DIR / self.UPLOAD_DIR).resolve()


@lru_cache
def get_settings() -> Settings:
    """Devuelve una sola instancia de Settings por proceso."""
    return Settings()


# Acceso directo: from app.core.config import settings
settings = get_settings()
