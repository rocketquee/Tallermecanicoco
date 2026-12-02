"""Parámetros editables del sistema (AUT-08, PAG-06)."""

from pydantic import BaseModel, ConfigDict, Field


class ParametroOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clave: str
    valor: str
    descripcion: str | None
    activo: bool


class ParametroUpdateIn(BaseModel):
    valor: str = Field(..., min_length=1, max_length=100)
    descripcion: str | None = None
