"""Pólizas de seguro por vehículo (VEH-04, VEH-05)."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PolizaCreateIn(BaseModel):
    vehiculo_id: int = Field(..., gt=0)
    aseguradora: str = Field(..., min_length=2, max_length=100)
    numero_poliza: str = Field(..., min_length=2, max_length=50)
    vigencia_inicio: date
    vigencia_fin: date
    cobertura: Optional[str] = None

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
