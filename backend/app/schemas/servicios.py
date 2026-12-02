"""Schemas del catalogo de servicios de mano de obra (ORD-10).

El listado se usa en el modal de avance del mecanico para elegir el trabajo
realizado. Igual que con las refacciones, no se exponen precios: el backend
resuelve ``servicios.precio_mano_obra`` al registrar el avance (SEG-18).
"""

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ServicioCreateIn(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=150)
    descripcion: Optional[str] = None
    precio_mano_obra: Decimal = Field(..., ge=0, max_digits=12, decimal_places=2)
    duracion_estimada_horas: Optional[Decimal] = Field(None, ge=0, max_digits=4, decimal_places=1)
    clave_prod_serv: Optional[str] = Field(None, max_length=8)
    clave_unidad: Optional[str] = Field(None, max_length=3)


class ServicioUpdateIn(BaseModel):
    nombre: Optional[str] = Field(None, min_length=3, max_length=150)
    descripcion: Optional[str] = None
    precio_mano_obra: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    duracion_estimada_horas: Optional[Decimal] = Field(None, ge=0, max_digits=4, decimal_places=1)
    clave_prod_serv: Optional[str] = Field(None, max_length=8)
    clave_unidad: Optional[str] = Field(None, max_length=3)
    activo: Optional[bool] = None


class ServicioDisponibleOut(BaseModel):
    """Servicio vigente que el mecanico puede cargar a una orden."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: Optional[str] = None
    duracion_estimada_horas: Optional[Decimal] = None
    activo: bool


class ServicioAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: Optional[str] = None
    precio_mano_obra: Decimal
    duracion_estimada_horas: Optional[Decimal] = None
    clave_prod_serv: Optional[str] = None
    clave_unidad: Optional[str] = None
    activo: bool
