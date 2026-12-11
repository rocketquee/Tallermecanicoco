"""Pólizas de seguro por vehículo (VEH-04, VEH-05)."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PolizaCreateIn(BaseModel):
    vehiculo_id: int = Field(..., gt=0)
    aseguradora: str = Field(..., min_length=2, max_length=100)
    numero_poliza: str = Field(..., min_length=2, max_length=50)
    vigencia_inicio: date
    vigencia_fin: date
    cobertura: Optional[str] = None

    @field_validator("aseguradora", "numero_poliza", "cobertura", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @model_validator(mode="after")
    def _validar_vigencia(self) -> "PolizaCreateIn":
        if self.vigencia_fin < self.vigencia_inicio:
            raise ValueError("vigencia_fin no puede ser anterior a vigencia_inicio")
        return self


class PolizaUpdateIn(BaseModel):
    vehiculo_id: Optional[int] = Field(None, gt=0)
    aseguradora: Optional[str] = Field(None, min_length=2, max_length=100)
    numero_poliza: Optional[str] = Field(None, min_length=2, max_length=50)
    vigencia_inicio: Optional[date] = None
    vigencia_fin: Optional[date] = None
    cobertura: Optional[str] = None
    activo: Optional[bool] = None

    @field_validator("aseguradora", "numero_poliza", "cobertura", mode="before")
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


class PolizaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehiculo_id: int
    vehiculo_placas: str
    aseguradora: str
    numero_poliza: str
    vigencia_inicio: date
    vigencia_fin: date
    cobertura: Optional[str]
    activo: bool
    created_at: datetime
