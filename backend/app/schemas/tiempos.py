"""Schemas Pydantic para cronómetro de trabajo (Bloque 4 - Mecánico)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TiempoTrabajoIniciar(BaseModel):
    """Iniciar cronómetro: tarea a realizar."""

    orden_id: int = Field(..., gt=0)
    tarea: str = Field(..., max_length=150, description="Descripción de la tarea a cronometrar")


class TiempoTrabajoDetener(BaseModel):
    """Detener cronómetro (se identifica por mecánico actual)."""

    pass


class TiempoTrabajoOut(BaseModel):
    """Registro de tiempo en la respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    mecanico_id: int
    tarea: str
    inicio: datetime
    fin: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    activo: bool
    duracion_segundos: Optional[int] = None  # Calculado si fin existe


class TiempoAbiertoOut(BaseModel):
    """Cronómetro actualmente abierto del mecánico autenticado."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    tarea: str
    inicio: datetime
    segundos_transcurridos: int  # Tiempo transcurrido desde inicio hasta ahora