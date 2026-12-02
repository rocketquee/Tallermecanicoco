"""Contratos de cierre, facturación DEMO y cancelación (FAC-01 a FAC-05)."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator



class FacturaCreateIn(BaseModel):
    """Datos SAT capturados por factura; el emisor es ficticio DEMO."""

    uso_cfdi: str = Field(..., min_length=2, max_length=10)
    forma_pago: str = Field(..., min_length=1, max_length=10)
    metodo_pago: Literal["PUE", "PPD"]
    acepta_demo: Literal[True] = Field(
        ..., description="Confirma que el documento ficticio no tiene validez fiscal"
    )

    @field_validator("uso_cfdi", "forma_pago", mode="before")
    @classmethod
    def _limpiar(cls, valor: object) -> object:
        return valor.strip().upper() if isinstance(valor, str) else valor


class CancelacionFacturaIn(BaseModel):
    motivo: str = Field(..., min_length=3, max_length=2000)

    @field_validator("motivo", mode="before")
    @classmethod
    def _limpiar_motivo(cls, valor: object) -> object:
        return " ".join(valor.split()) if isinstance(valor, str) else valor


class AutorizacionSaldoIn(BaseModel):
    motivo: str = Field(..., min_length=3, max_length=500)

    @field_validator("motivo", mode="before")
    @classmethod
    def _limpiar_motivo(cls, valor: object) -> object:
        return " ".join(valor.split()) if isinstance(valor, str) else valor


class ConfirmarTimbradoIn(BaseModel):
    """Resultado devuelto por un PAC externo para cerrar el comprobante."""

    numero_factura: str = Field(..., min_length=1, max_length=50)
    uuid_cfdi: UUID
    fecha_timbrado: datetime
    rfc_pac: str = Field(..., min_length=12, max_length=13)
    no_certificado_sat: str = Field(..., min_length=1, max_length=40)
    sello_cfdi: str = Field(..., min_length=1)
    sello_sat: str = Field(..., min_length=1)


class AutorizacionSaldoOut(BaseModel):
    autorizacion_id: int
    orden_id: int
    estado: Literal["Aprobada"]
    saldo: Decimal
    aprobado_por: str
    fecha_resolucion: datetime
    mensaje: str


class FacturaOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    orden_id: int
    numero_factura: Optional[str]
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    estado: Literal["Borrador", "Timbrada", "Cancelada"]
    uuid_cfdi: Optional[str]
    uso_cfdi: Optional[str]
    forma_pago: Optional[str]
    metodo_pago: Optional[str]
    motivo_cancelacion: Optional[str]
    cancelada_por: Optional[str]
    fecha_cancelacion: Optional[datetime]
    datos_cfdi: Optional[dict[str, Any]]
    created_at: datetime
    activo: bool
    advertencia: Optional[str] = None

    @model_validator(mode="after")
    def _advertencia_snapshot(self) -> "FacturaOut":
        if self.datos_cfdi:
            self.advertencia = self.datos_cfdi.get("Advertencia")
        return self
