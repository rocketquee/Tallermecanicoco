"""Schemas Pydantic para notas internas de la orden (Bloque 4 - Mecánico)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class NotaOrdenBase(BaseModel):
    """Campos base de una nota interna."""

    visibilidad: str = Field(
        "Taller",
        pattern="^(Taller|Administracion)$",
        description="Taller = visible para mecánico y recepción; Administracion = solo admin",
    )
    texto: str = Field(..., min_length=1, description="Contenido de la nota")


class NotaOrdenCreate(NotaOrdenBase):
    """Crear una nota interna."""

    pass


class NotaOrdenOut(NotaOrdenBase):
    """Nota en la respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    usuario_id: int
    usuario_nombre: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    activo: bool