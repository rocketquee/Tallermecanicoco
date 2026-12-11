"""Schemas Pydantic para citas (Bloque 12 - Módulo Premium).

Agenda de recepción: Administrador y Recepción.
"""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _normalizar_fecha_naive(dt: datetime) -> datetime:
    """Convierte un datetime con zona horaria a hora local naive para PostgreSQL TIMESTAMP."""
    if dt.tzinfo is not None:
        return dt.astimezone().replace(tzinfo=None)
    return dt


class CitaBase(BaseModel):
    """Campos base de una cita."""

    cliente_id: int = Field(..., gt=0, description="Dueño del vehículo")
    vehiculo_id: int = Field(..., gt=0, description="Vehículo a citar")
    fecha_hora: datetime = Field(..., description="Fecha y hora de la cita")
    duracion_min: int = Field(60, ge=15, le=480, description="Duración en minutos")
    motivo: Optional[str] = Field(None, max_length=255)
    servicio_id: Optional[int] = Field(None, gt=0, description="Servicio estimado")
    mecanico_id: Optional[int] = Field(None, gt=0, description="Mecánico asignado")
    estado: str = Field(
        "Agendada",
        pattern="^(Agendada|Confirmada|Cumplida|No_asistio|Cancelada)$",
    )
    recogida_domicilio: bool = False
    direccion_recogida: Optional[str] = Field(None, max_length=255)
    requiere_auto_cortesia: bool = False
    notas: Optional[str] = None

    @field_validator("motivo", "direccion_recogida", "notas", mode="before")
    @classmethod
    def _limpiar_texto_opcional(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @field_validator("recogida_domicilio", "requiere_auto_cortesia", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")

    @field_validator("fecha_hora", mode="before")
    @classmethod
    def _validar_fecha_no_pasado(cls, valor):
        """Al crear, la fecha no puede estar en el pasado (soporta ISO con Z)."""
        if isinstance(valor, str):
            try:
                dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
            except ValueError:
                return valor
        elif isinstance(valor, datetime):
            dt = valor
        else:
            return valor

        if dt.tzinfo is not None:
            ahora = datetime.now(timezone.utc)
            if dt.astimezone(timezone.utc) < ahora:
                raise ValueError("La fecha/hora de la cita no puede estar en el pasado")
            return _normalizar_fecha_naive(dt)

        if dt < datetime.now():
            raise ValueError("La fecha/hora de la cita no puede estar en el pasado")
        return dt


class CitaCreate(CitaBase):
    """Crear cita: cliente y vehiculo obligatorios; fecha en el futuro."""

    pass


class CitaUpdate(BaseModel):
    """Actualización parcial de cita."""

    cliente_id: Optional[int] = Field(None, gt=0)
    vehiculo_id: Optional[int] = Field(None, gt=0)
    fecha_hora: Optional[datetime] = None
    duracion_min: Optional[int] = Field(None, ge=15, le=480)
    motivo: Optional[str] = Field(None, max_length=255)
    servicio_id: Optional[int] = Field(None, gt=0)
    mecanico_id: Optional[int] = Field(None, gt=0)
    estado: Optional[str] = Field(
        None,
        pattern="^(Agendada|Confirmada|Cumplida|No_asistio|Cancelada)$",
    )
    recogida_domicilio: Optional[bool] = None
    direccion_recogida: Optional[str] = Field(None, max_length=255)
    requiere_auto_cortesia: Optional[bool] = None
    notas: Optional[str] = None
    activo: Optional[bool] = None

    @field_validator("motivo", "direccion_recogida", "notas", mode="before")
    @classmethod
    def _limpiar_texto_opcional(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @field_validator("recogida_domicilio", "requiere_auto_cortesia", "activo", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")

    @field_validator("fecha_hora", mode="before")
    @classmethod
    def _normalizar_fecha_update(cls, valor: object) -> object:
        if isinstance(valor, str):
            try:
                dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
                return _normalizar_fecha_naive(dt)
            except ValueError:
                return valor
        if isinstance(valor, datetime):
            return _normalizar_fecha_naive(valor)
        return valor

    @model_validator(mode="after")
    def _al_menos_uno(self) -> "CitaUpdate":
        if not any(v is not None for v in self.model_dump(exclude_unset=True).values()):
            raise ValueError("Envíe al menos un campo para actualizar")
        return self


class CitaCancelar(BaseModel):
    """Cancelar cita: motivo obligatorio."""

    motivo: str = Field(..., min_length=1, max_length=500, description="Motivo de la cancelación")


class CitaOut(BaseModel):
    """Cita tal como se devuelve al frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    vehiculo_id: int
    fecha_hora: datetime
    duracion_min: int
    motivo: Optional[str]
    servicio_id: Optional[int]
    mecanico_id: Optional[int]
    estado: str
    recogida_domicilio: bool
    direccion_recogida: Optional[str]
    requiere_auto_cortesia: bool
    notas: Optional[str]
    creada_por: Optional[int]
    orden_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    activo: bool

    # Relaciones cargadas (opcionales en la respuesta)
    cliente_nombre: Optional[str] = None
    cliente_categoria: Optional[str] = None
    vehiculo_placas: Optional[str] = None
    vehiculo_marca: Optional[str] = None
    vehiculo_modelo: Optional[str] = None
    servicio_nombre: Optional[str] = None
    mecanico_nombre: Optional[str] = None
    creador_nombre: Optional[str] = None


class CitasConteoPorHora(BaseModel):
    """Conteo de citas en una franja horaria para avisar de saturación."""

    fecha_hora: datetime
    total: int
    aviso_saturacion: bool = False