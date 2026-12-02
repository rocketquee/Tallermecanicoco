"""Schemas Pydantic para fotos del vehículo (Bloque 5 - Fotos)."""

from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field


class FotoVehiculoBase(BaseModel):
    """Campos base de una foto."""

    etapa: str = Field(
        ...,
        pattern="^(Ingreso|Proceso|Entrega)$",
        description="Etapa: Ingreso, Proceso o Entrega",
    )
    firma_conformidad: bool = Field(False, description="Solo para etapa Entrega")
    descripcion: Optional[str] = Field(None, max_length=255)
    zona: Optional[str] = Field(None, max_length=60)
    origen: str = Field(
        "Camara_Celular",
        pattern="^(App|Camara_Celular|WhatsApp)$",
        description="Origen: App, Camara_Celular o WhatsApp",
    )


class FotoVehiculoCreate(FotoVehiculoBase):
    """Crear foto (los metadatos técnicos vienen del backend)."""

    pass


class FotoVehiculoUpdate(BaseModel):
    """Actualizar metadatos de foto (solo Admin)."""

    descripcion: Optional[str] = Field(None, max_length=255)
    zona: Optional[str] = Field(None, max_length=60)
    firma_conformidad: Optional[bool] = None
    activo: Optional[bool] = None


class FotoVehiculoOut(FotoVehiculoBase):
    """Foto en la respuesta (con URL firmada y metadatos)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    url_foto: str  # URL firmada de corta duración
    subida_por: Optional[int]
    mime_type: Optional[str]
    tamano_bytes: Optional[int]
    sha256: Optional[str]
    whatsapp_message_id: Optional[str]
    tomada_en: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    activo: bool


class FotosBatchUploadOut(BaseModel):
    """Respuesta de subida en lote."""

    subidas: List[FotoVehiculoOut]
    errores: List[str]
    total_subidas: int
    total_errores: int


class EtapaFoto(str, Enum):
    """Etapa de la foto."""
    Ingreso = "Ingreso"
    Proceso = "Proceso"
    Entrega = "Entrega"


class OrigenFoto(str, Enum):
    """Origen de la foto."""
    App = "App"
    Camara_Celular = "Camara_Celular"
    WhatsApp = "WhatsApp"