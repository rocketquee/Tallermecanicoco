"""Schemas Pydantic para el catálogo de marcas y modelos (Bloque 12 - Módulo Premium).

Solo lectura para todos los roles: se usa en selectores al registrar/editar vehículos.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CatalogoMarcaOut(BaseModel):
    """Marca del catálogo para el selector."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str = Field(..., max_length=60)
    pais_origen: Optional[str] = Field(None, max_length=40)
    es_lujo: bool
    created_at: datetime
    updated_at: datetime
    activo: bool


class CatalogoModeloOut(BaseModel):
    """Modelo del catálogo para el selector dependiente."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    marca_id: int
    nombre: str = Field(..., max_length=80)
    tipo_carroceria: Optional[str] = Field(None, max_length=20)
    anio_inicio: Optional[int] = Field(None, ge=1900)
    created_at: datetime
    updated_at: datetime
    activo: bool


class CatalogoMarcaCreate(BaseModel):
    """Crear marca (solo Administrador)."""

    nombre: str = Field(..., min_length=1, max_length=60)
    pais_origen: Optional[str] = Field(None, max_length=40)
    es_lujo: bool = False


class CatalogoMarcaUpdate(BaseModel):
    """Actualizar marca (solo Administrador)."""

    nombre: Optional[str] = Field(None, min_length=1, max_length=60)
    pais_origen: Optional[str] = Field(None, max_length=40)
    es_lujo: Optional[bool] = None
    activo: Optional[bool] = None


class CatalogoModeloCreate(BaseModel):
    """Crear modelo (solo Administrador)."""

    marca_id: int = Field(..., gt=0)
    nombre: str = Field(..., min_length=1, max_length=80)
    tipo_carroceria: Optional[str] = Field(
        None,
        pattern="^(Sedan|Coupe|Convertible|SUV|Hatchback|Deportivo|Hipercar|Pickup|Otro)$",
    )
    anio_inicio: Optional[int] = Field(None, ge=1900)


class CatalogoModeloUpdate(BaseModel):
    """Actualizar modelo (solo Administrador)."""

    nombre: Optional[str] = Field(None, min_length=1, max_length=80)
    tipo_carroceria: Optional[str] = Field(
        None,
        pattern="^(Sedan|Coupe|Convertible|SUV|Hatchback|Deportivo|Hipercar|Pickup|Otro)$",
    )
    anio_inicio: Optional[int] = Field(None, ge=1900)
    activo: Optional[bool] = None