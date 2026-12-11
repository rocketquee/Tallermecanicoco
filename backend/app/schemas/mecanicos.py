"""Salida pública de mecánicos para asignación de órdenes."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MecanicoCreateIn(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=150)
    telefono: str | None = Field(None, max_length=20)
    correo: str | None = Field(None, max_length=150)
    especialidad: str | None = Field(None, max_length=100)
    notas: str | None = None

    @field_validator("nombre", "telefono", "correo", "especialidad", "notas", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor


class MecanicoUpdateIn(BaseModel):
    nombre: str | None = Field(None, min_length=3, max_length=150)
    telefono: str | None = Field(None, max_length=20)
    correo: str | None = Field(None, max_length=150)
    especialidad: str | None = Field(None, max_length=100)
    notas: str | None = None
    activo: bool | None = None

    @field_validator("nombre", "telefono", "correo", "especialidad", "notas", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @field_validator("activo", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")


class MecanicoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    especialidad: str | None = None
    telefono: str | None = None
    correo: str | None = None
    notas: str | None = None
    activo: bool
