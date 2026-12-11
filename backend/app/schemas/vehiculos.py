"""Schemas Pydantic para vehiculos (VEH-01 a VEH-08 + Bloque 12 ficha técnica).

Se usan tanto en el modulo de vehiculos como anidados en la ficha del cliente.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Un vehiculo clasico puede ser de 1900 en adelante; se admite un año
# modelo por delante del actual porque las agencias los venden asi.
ANIO_MINIMO = 1900
ANIO_MAXIMO = date.today().year + 1

# Enums que coinciden con la BD (sql/12_modulo_premium.sql)
TIPO_CARROCERIA = Literal[
    "Sedan", "Coupe", "Convertible", "SUV", "Hatchback", "Deportivo", "Hipercar", "Pickup", "Otro"
]
TIPO_COMBUSTIBLE = Literal[
    "Gasolina", "Diesel", "Hibrido", "Hibrido_Enchufable", "Electrico"
]
TIPO_TRANSMISION = Literal["Automatica", "Manual", "Doble_Embrague", "CVT"]
TIPO_TRACCION = Literal["Delantera", "Trasera", "Integral"]


class VehiculoCampos(BaseModel):
    """Columnas del vehiculo, sin validadores (base de entrada y salida)."""

    cliente_id: int = Field(..., gt=0, description="Dueño del vehiculo")
    # Referencia opcional al catálogo (Bloque 12)
    modelo_id: Optional[int] = Field(None, gt=0, description="ID del modelo en catálogo")
    placas: str = Field(..., min_length=4, max_length=20, examples=["PPG-001-A"])
    vin: Optional[str] = Field(
        None,
        max_length=50,
        description="Numero de serie; el estandar es de 17 caracteres (VEH-01)",
    )
    marca: str = Field(..., min_length=1, max_length=50, examples=["Porsche"])
    modelo: str = Field(..., min_length=1, max_length=50, examples=["911 Carrera"])
    version: Optional[str] = Field(None, max_length=80, examples=["GTB"])
    anio: int = Field(..., ge=ANIO_MINIMO, le=ANIO_MAXIMO, examples=[2021])
    color: Optional[str] = Field(None, max_length=30)
    kilometraje_entrada: Optional[int] = Field(
        None, ge=0, description="Kilometraje al ingresar al taller (VEH-02)"
    )
    valor_aproximado: Optional[Decimal] = Field(
        None,
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Valor estimado para la custodia del vehiculo",
    )

    # --- Ficha técnica (Bloque 12, todas opcionales) ---
    tipo_carroceria: Optional[TIPO_CARROCERIA] = None
    combustible: Optional[TIPO_COMBUSTIBLE] = None
    transmision: Optional[TIPO_TRANSMISION] = None
    traccion: Optional[TIPO_TRACCION] = None
    motor: Optional[str] = Field(None, max_length=80, examples=["3.9 V8 Twin-Turbo"])
    cilindros: Optional[int] = Field(None, ge=1, le=16, examples=[8])
    potencia_hp: Optional[int] = Field(None, ge=1, le=2000, examples=[670])
    numero_motor: Optional[str] = Field(None, max_length=50)
    color_interior: Optional[str] = Field(None, max_length=40, examples=["Rojo"])
    numero_puertas: Optional[int] = Field(None, ge=1, le=5, examples=[2])
    ultimo_servicio_km: Optional[int] = Field(None, ge=0)
    notas_tecnicas: Optional[str] = Field(None, max_length=2000)


class VehiculoBase(VehiculoCampos):
    """Entrada: normaliza placas, VIN y textos antes de tocar la BD."""

    @field_validator("placas", "vin", "numero_motor", mode="before")
    @classmethod
    def _normalizar_identificadores(cls, valor: object) -> object:
        """Quita espacios y pasa a mayusculas placas, VIN y numero de motor."""
        if isinstance(valor, str):
            valor = valor.strip().upper()
            return valor or None
        return valor

    @field_validator("marca", "modelo", "version", "color", "color_interior", "motor", "notas_tecnicas", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @model_validator(mode="after")
    def _validar_tecnicos(self) -> "VehiculoBase":
        """Validaciones cruzadas de campos técnicos."""
        # ultimo_servicio_km no mayor que kilometraje_entrada (si ambos presentes)
        if self.ultimo_servicio_km is not None and self.kilometraje_entrada is not None:
            if self.ultimo_servicio_km > self.kilometraje_entrada:
                raise ValueError(
                    "ultimo_servicio_km no puede ser mayor que kilometraje_entrada"
                )
        return self


class VehiculoCreate(VehiculoBase):
    """Alta de vehiculo: ``cliente_id`` debe existir (lo valida la FK)."""


class VehiculoUpdate(VehiculoBase):
    """Actualizacion parcial: solo se aplican los campos enviados."""

    cliente_id: Optional[int] = Field(None, gt=0)  # type: ignore[assignment]
    modelo_id: Optional[int] = Field(None, gt=0)
    placas: Optional[str] = Field(None, min_length=4, max_length=20)  # type: ignore[assignment]
    vin: Optional[str] = Field(None, max_length=50)
    marca: Optional[str] = Field(None, min_length=1, max_length=50)  # type: ignore[assignment]
    modelo: Optional[str] = Field(None, min_length=1, max_length=50)  # type: ignore[assignment]
    version: Optional[str] = Field(None, max_length=80)
    anio: Optional[int] = Field(None, ge=ANIO_MINIMO, le=ANIO_MAXIMO)  # type: ignore[assignment]
    color: Optional[str] = Field(None, max_length=30)
    kilometraje_entrada: Optional[int] = Field(None, ge=0)
    valor_aproximado: Optional[Decimal] = Field(
        None, ge=0, max_digits=12, decimal_places=2
    )
    tipo_carroceria: Optional[TIPO_CARROCERIA] = None
    combustible: Optional[TIPO_COMBUSTIBLE] = None
    transmision: Optional[TIPO_TRANSMISION] = None
    traccion: Optional[TIPO_TRACCION] = None
    motor: Optional[str] = Field(None, max_length=80)
    cilindros: Optional[int] = Field(None, ge=1, le=16)
    potencia_hp: Optional[int] = Field(None, ge=1, le=2000)
    numero_motor: Optional[str] = Field(None, max_length=50)
    color_interior: Optional[str] = Field(None, max_length=40)
    numero_puertas: Optional[int] = Field(None, ge=1, le=5)
    ultimo_servicio_km: Optional[int] = Field(None, ge=0)
    notas_tecnicas: Optional[str] = Field(None, max_length=2000)
    activo: Optional[bool] = Field(None, description="Borrado logico (SEG-07)")

    @field_validator("activo", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")

    @model_validator(mode="after")
    def _rechazar_nulos_obligatorios(self) -> "VehiculoUpdate":
        """Un ``null`` explicito en una columna NOT NULL daria un 500."""
        obligatorios = ("cliente_id", "placas", "marca", "modelo", "anio", "activo")
        nulos = [
            campo
            for campo in obligatorios
            if campo in self.model_fields_set and getattr(self, campo) is None
        ]
        if nulos:
            raise ValueError(
                f"estos campos no admiten null: {', '.join(nulos)}"
            )
        return self


class VehiculoOut(VehiculoCampos):
    """Vehiculo tal como se devuelve al frontend (sin revalidar la entrada)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    activo: bool


# Schema específico para que el Mecánico edite solo campos técnicos permitidos
class VehiculoMecanicoUpdate(BaseModel):
    """Campos que el Mecánico puede editar en vehículos de sus órdenes asignadas."""

    motor: Optional[str] = Field(None, max_length=80)
    transmision: Optional[TIPO_TRANSMISION] = None
    traccion: Optional[TIPO_TRACCION] = None
    combustible: Optional[TIPO_COMBUSTIBLE] = None
    color_interior: Optional[str] = Field(None, max_length=40)
    notas_tecnicas: Optional[str] = Field(None, max_length=2000)
    kilometraje_entrada: Optional[int] = Field(None, ge=0)
