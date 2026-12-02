"""Interfaz de almacenamiento de objetos compatible con S3 (Bloque 5 - Fotos).

Abstracción para no depender de un proveedor específico.
Implementaciones:
- LocalStorage: desarrollo (guarda en disco local)
- R2Storage: producción (Cloudflare R2 vía boto3)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import BinaryIO, Optional
import hashlib
import io
import os
import uuid

from app.core.config import settings


@dataclass
class UploadResult:
    """Resultado de una subida exitosa."""
    key: str                    # Clave única del objeto en el bucket
    url: str                    # URL pública o firmada para acceso
    sha256: str                 # Hash SHA-256 del contenido
    size_bytes: int             # Tamaño en bytes
    mime_type: str              # Tipo MIME detectado


@dataclass
class SignedUrlResult:
    """URL firmada para acceso temporal."""
    url: str
    expires_at: datetime


class StorageBackend(ABC):
    """Interfaz base para backends de almacenamiento S3-compatibles."""

    @abstractmethod
    def upload(
        self,
        file_obj: BinaryIO,
        key: str,
        mime_type: str,
        *,
        metadata: Optional[dict] = None,
    ) -> UploadResult:
        """Sube un archivo y devuelve metadatos."""
        ...

    @abstractmethod
    def download(self, key: str) -> Optional[bytes]:
        """Descarga el contenido completo (útil para thumbnails, etc.)."""
        ...

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Borra un objeto (solo Admin con motivo). Devuelve True si existía."""
        ...

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Verifica si existe un objeto."""
        ...

    @abstractmethod
    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 3600,
        method: str = "GET",
    ) -> SignedUrlResult:
        """Genera URL firmada de corta duración (nunca URLs públicas)."""
        ...

    @abstractmethod
    def get_metadata(self, key: str) -> Optional[dict]:
        """Obtiene metadatos del objeto sin descargarlo."""
        ...


class LocalStorage(StorageBackend):
    """Implementación local para desarrollo.

    Guarda archivos en `settings.UPLOAD_DIR` (configurable vía .env).
    Las URLs firmadas son URLs locales que expiran (simulado).
    """

    def __init__(self, base_path: Optional[str] = None):
        self.base_path = base_path or settings.UPLOAD_DIR
        os.makedirs(self.base_path, exist_ok=True)
        # Cache simple de URLs firmadas en memoria (dev only)
        self._signed_cache: dict[str, tuple[str, datetime]] = {}

    def _full_path(self, key: str) -> str:
        # Sanitizar key para evitar path traversal
        safe_key = key.replace("..", "").lstrip("/")
        return os.path.join(self.base_path, safe_key)

    def upload(
        self,
        file_obj: BinaryIO,
        key: str,
        mime_type: str,
        *,
        metadata: Optional[dict] = None,
    ) -> UploadResult:
        full_path = self._full_path(key)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        # Calcular SHA-256 mientras escribimos
        hasher = hashlib.sha256()
        size = 0

        with open(full_path, "wb") as f:
            while chunk := file_obj.read(8192):
                hasher.update(chunk)
                f.write(chunk)
                size += len(chunk)

        sha256_hex = hasher.hexdigest()

        # Guardar metadatos en archivo .meta.json junto al archivo
        if metadata:
            import json
            meta_path = full_path + ".meta.json"
            with open(meta_path, "w") as mf:
                json.dump({
                    "mime_type": mime_type,
                    "size_bytes": size,
                    "sha256": sha256_hex,
                    "uploaded_at": datetime.utcnow().isoformat(),
                    **metadata,
                }, mf)

        # URL local para desarrollo (puerto del backend)
        url = f"http://localhost:{settings.PORT}/api/v1/storage/local/{key}"

        return UploadResult(
            key=key,
            url=url,
            sha256=sha256_hex,
            size_bytes=size,
            mime_type=mime_type,
        )

    def download(self, key: str) -> Optional[bytes]:
        full_path = self._full_path(key)
        if not os.path.exists(full_path):
            return None
        with open(full_path, "rb") as f:
            return f.read()

    def delete(self, key: str) -> bool:
        full_path = self._full_path(key)
        meta_path = full_path + ".meta.json"
        deleted = False
        if os.path.exists(full_path):
            os.remove(full_path)
            deleted = True
        if os.path.exists(meta_path):
            os.remove(meta_path)
        return deleted

    def exists(self, key: str) -> bool:
        return os.path.exists(self._full_path(key))

    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 3600,
        method: str = "GET",
    ) -> SignedUrlResult:
        # En dev: URL local con token simple (simulado)
        token = uuid.uuid4().hex[:16]
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        cache_key = f"{key}:{token}"
        self._signed_cache[cache_key] = (key, expires_at)

        url = f"http://localhost:{settings.PORT}/api/v1/storage/local/{key}?token={token}&exp={int(expires_at.timestamp())}"
        return SignedUrlResult(url=url, expires_at=expires_at)

    def get_metadata(self, key: str) -> Optional[dict]:
        full_path = self._full_path(key)
        meta_path = full_path + ".meta.json"
        if not os.path.exists(meta_path):
            return None
        import json
        with open(meta_path, "r") as f:
            return json.load(f)

    def validate_signed_token(self, key: str, token: str, exp: int) -> bool:
        """Valida token de URL firmada local (solo dev)."""
        cache_key = f"{key}:{token}"
        if cache_key not in self._signed_cache:
            return False
        _, expires_at = self._signed_cache[cache_key]
        if datetime.utcnow() > expires_at:
            del self._signed_cache[cache_key]
            return False
        return True


class R2Storage(StorageBackend):
    """Implementación para Cloudflare R2 usando boto3.

    Requiere variables de entorno:
    - R2_ACCOUNT_ID
    - R2_ACCESS_KEY_ID
    - R2_SECRET_ACCESS_KEY
    - R2_BUCKET_NAME
    - R2_PUBLIC_URL (opcional, para URL base personalizada)
    """

    def __init__(self):
        try:
            import boto3
            from botocore.config import Config
        except ImportError:
            raise RuntimeError("boto3 no instalado. Ejecuta: pip install boto3")

        self.bucket_name = settings.R2_BUCKET_NAME
        self.public_url = settings.R2_PUBLIC_URL

        self.client = boto3.client(
            "s3",
            endpoint_url=f"https://{settings.R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
            aws_access_key_id=settings.R2_ACCESS_KEY_ID,
            aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
            region_name="auto",
            config=Config(signature_version="s3v4"),
        )

    def _ensure_bucket(self):
        try:
            self.client.head_bucket(Bucket=self.bucket_name)
        except self.client.exceptions.ClientError:
            self.client.create_bucket(Bucket=self.bucket_name)

    def upload(
        self,
        file_obj: BinaryIO,
        key: str,
        mime_type: str,
        *,
        metadata: Optional[dict] = None,
    ) -> UploadResult:
        self._ensure_bucket()

        # Calcular SHA-256 y tamaño
        hasher = hashlib.sha256()
        file_obj.seek(0)
        content = file_obj.read()
        hasher.update(content)
        size = len(content)
        sha256_hex = hasher.hexdigest()

        # Subir
        extra_args = {
            "ContentType": mime_type,
            "Metadata": {k: str(v) for k, v in (metadata or {}).items()},
        }
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=content,
            **extra_args,
        )

        # URL firmada por defecto (nunca pública directa)
        signed = self.generate_signed_url(key, expires_in=3600)

        return UploadResult(
            key=key,
            url=signed.url,
            sha256=sha256_hex,
            size_bytes=size,
            mime_type=mime_type,
        )

    def download(self, key: str) -> Optional[bytes]:
        try:
            resp = self.client.get_object(Bucket=self.bucket_name, Key=key)
            return resp["Body"].read()
        except self.client.exceptions.NoSuchKey:
            return None

    def delete(self, key: str) -> bool:
        try:
            self.client.delete_object(Bucket=self.bucket_name, Key=key)
            return True
        except self.client.exceptions.NoSuchKey:
            return False

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except self.client.exceptions.NoSuchKey:
            return False

    def generate_signed_url(
        self,
        key: str,
        *,
        expires_in: int = 3600,
        method: str = "GET",
    ) -> SignedUrlResult:
        self._ensure_bucket()
        url = self.client.generate_presigned_url(
            ClientMethod="get_object" if method == "GET" else "put_object",
            Params={"Bucket": self.bucket_name, "Key": key},
            ExpiresIn=expires_in,
        )
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        return SignedUrlResult(url=url, expires_at=expires_at)

    def get_metadata(self, key: str) -> Optional[dict]:
        try:
            resp = self.client.head_object(Bucket=self.bucket_name, Key=key)
            return {
                "size_bytes": resp.get("ContentLength"),
                "mime_type": resp.get("ContentType"),
                "sha256": resp.get("Metadata", {}).get("sha256"),
                "etag": resp.get("ETag", "").strip('"'),
                "last_modified": resp.get("LastModified"),
                "metadata": resp.get("Metadata", {}),
            }
        except self.client.exceptions.NoSuchKey:
            return None


# Factory para obtener la implementación según entorno
def get_storage_backend() -> StorageBackend:
    """Devuelve la implementación configurada."""
    if settings.APP_ENV == "production":
        return R2Storage()
    return LocalStorage()


# Función helper para generar keys consistentes
def generate_photo_key(orden_id: int, etapa: str, original_filename: str) -> str:
    """Genera clave única: ordenes/{orden_id}/{etapa}/{uuid}_{filename_limpio}."""
    import re
    # Limpiar nombre: solo alfanumérico, guiones, puntos
    clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", original_filename)
    clean_name = clean_name[:100]  # Límite razonable
    unique = uuid.uuid4().hex[:12]
    return f"ordenes/{orden_id}/{etapa}/{unique}_{clean_name}"