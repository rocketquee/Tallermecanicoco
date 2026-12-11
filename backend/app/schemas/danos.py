"""Schemas Pydantic para daños del vehículo (Bloque 4 - Mecánico)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DanoVehiculoBase(BaseModel):
    """Campos base de un daño."""

    zona: str = Field(..., max_length=60, description="Zona del auto: frente, costado izq., costado der., atrás, techo, rines, interior")
    tipo: str = Field(..., max_length=40, description="Tipo: rayón, golpe, abolladura, piedra, otro")
    descripcion: Optional[str] = Field(None, max_length=255)
    es_previo: bool = Field(True, description="True = daño preexistente al ingreso, False = detectado en taller")
    foto_id: Optional[int] = Field(None, gt=0, description="Foto de evidencia (opcional)")

    @field_validator("es_previo", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")


class DanoVehiculoCreate(DanoVehiculoBase):
    """Crear un daño."""

    pass


class DanoVehiculoUpdate(BaseModel):
    """Actualizar un daño (parcial)."""

    zona: Optional[str] = Field(None, max_length=60)
    tipo: Optional[str] = Field(None, max_length=40)
    descripcion: Optional[str] = Field(None, max_length=255)
    es_previo: Optional[bool] = None
    foto_id: Optional[int] = Field(None, gt=0)
    activo: Optional[bool] = None

    @field_validator("es_previo", "activo", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")


class DanoVehiculoOut(DanoVehiculoBase):
    """Daño en la respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    registrado_por: Optional[int]
    created_at: datetime
    updated_at: datetime
    activo: bool
    foto_url: Optional[str] = None  # URL firmada si hay foto