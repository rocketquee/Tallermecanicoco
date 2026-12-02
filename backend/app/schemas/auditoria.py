"""Salidas de auditoría y trazabilidad."""

from datetime import datetime

from pydantic import BaseModel


class BitacoraOut(BaseModel):
    id: int
    usuario_id: int
    usuario_nombre: str
    tabla_afectada: str
    registro_id: int
    accion: str
    detalle: str | None
    created_at: datetime


class MovimientoInventarioOut(BaseModel):
    id: int
    refaccion_id: int
    refaccion_nombre: str
    tipo: str
    cantidad: int
    motivo: str | None
    usuario: str | None
    created_at: datetime


class HistorialEtapaOut(BaseModel):
    id: int
    etapa_anterior: str | None
    etapa_nueva: str
    usuario_id: int
    usuario_nombre: str
    created_at: datetime
