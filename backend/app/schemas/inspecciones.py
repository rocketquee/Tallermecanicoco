"""Schemas Pydantic para inspecciones (Bloque 4 - Mecánico).

Inspección de recepción y multipunto con plantilla configurable.
"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InspeccionPuntoBase(BaseModel):
    """Punto individual de una inspección."""

    categoria: str = Field(..., max_length=50)
    punto: str = Field(..., max_length=100)
    estado: str = Field(
        ...,
        pattern="^(Bueno|Atencion|Urgente|No_aplica)$",
        description="Resultado: Bueno / Atención / Urgente / No aplica",
    )
    nota: Optional[str] = Field(None, max_length=255)


class InspeccionPuntoCreate(InspeccionPuntoBase):
    """Crear/actualizar un punto de inspección."""

    pass


class InspeccionPuntoOut(InspeccionPuntoBase):
    """Punto de inspección en la respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    inspeccion_id: int
    created_at: datetime
    updated_at: datetime
    activo: bool


class InspeccionRecepcionBase(BaseModel):
    """Campos base de la inspección de recepción."""

    kilometraje: Optional[int] = Field(None, ge=0)
    nivel_combustible: Optional[int] = Field(None, ge=0, le=100)
    testigos_tablero: Optional[str] = None
    objetos_personales: Optional[str] = None
    observaciones: Optional[str] = None
    firma_cliente: bool = False

    @field_validator("firma_cliente", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")


class InspeccionRecepcionCreate(InspeccionRecepcionBase):
    """Crear/actualizar inspección de recepción."""

    puntos: List[InspeccionPuntoCreate] = Field(default_factory=list)


class InspeccionMultipuntoCreate(BaseModel):
    """Crear/actualizar inspección multipunto (solo puntos)."""

    puntos: List[InspeccionPuntoCreate] = Field(default_factory=list)


class InspeccionOut(BaseModel):
    """Inspección completa en la respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    tipo: str
    kilometraje: Optional[int]
    nivel_combustible: Optional[int]
    testigos_tablero: Optional[str]
    objetos_personales: Optional[str]
    observaciones: Optional[str]
    firma_cliente: bool
    realizada_por: Optional[int]
    created_at: datetime
    updated_at: datetime
    activo: bool
    puntos: List[InspeccionPuntoOut] = []


class PlantillaPuntoOut(BaseModel):
    """Punto de la plantilla de inspección."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: str
    categoria: str
    punto: str
    orden_visual: int
    activo: bool


class RecomendacionUrgenteOut(BaseModel):
    """Recomendación generada automáticamente desde puntos Urgentes."""

    model_config = ConfigDict(from_attributes=True)

    inspeccion_id: int
    categoria: str
    punto: str
    nota: Optional[str]
    orden_id: int