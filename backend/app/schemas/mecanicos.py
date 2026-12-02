"""Salida pública de mecánicos para asignación de órdenes."""

from pydantic import BaseModel, ConfigDict, Field


class MecanicoCreateIn(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=150)
    telefono: str | None = Field(None, max_length=20)
    correo: str | None = Field(None, max_length=150)
    especialidad: str | None = Field(None, max_length=100)
    notas: str | None = None


class MecanicoUpdateIn(BaseModel):
    nombre: str | None = Field(None, min_length=3, max_length=150)
    telefono: str | None = Field(None, max_length=20)
    correo: str | None = Field(None, max_length=150)
    especialidad: str | None = Field(None, max_length=100)
    notas: str | None = None
    activo: bool | None = None


class MecanicoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    especialidad: str | None = None
    telefono: str | None = None
    correo: str | None = None
    notas: str | None = None
    activo: bool
