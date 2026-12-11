"""Schemas Pydantic para Dashboard Premium (Bloque 6 - Panel Premium Admin)."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ============================================================
# Alertas
# ============================================================

class AlertaItem(BaseModel):
    """Una alerta individual para el centro de alertas."""

    model_config = ConfigDict(from_attributes=True)

    tipo: str = Field(..., description="Tipo: orden_retrasada, poliza_vence, stock_bajo, citas_hoy, autorizacion_pendiente, prestamo_vencido, trabajo_retrasado")
    titulo: str
    descripcion: str
    prioridad: str = Field(..., pattern="^(alta|media|baja)$")
    entidad_tipo: str = Field(..., description="orden, poliza, refaccion, cita, autorizacion, prestamo")
    entidad_id: int
    fecha: datetime
    url: Optional[str] = None  # Link para ir al detalle


class AlertasOut(BaseModel):
    """Respuesta completa del centro de alertas."""

    alertas: List[AlertaItem]
    total: int
    no_leidas: int
    actualizado_en: datetime


# ============================================================
# Dashboard Premium
# ============================================================

class OcupacionTaller(BaseModel):
    """Ocupación actual del taller."""

    autos_dentro: int
    capacidad_maxima: int = 10
    porcentaje: float

    @property
    def alerta_lleno(self) -> bool:
        return self.porcentaje >= 90


class AutosPorEtapa(BaseModel):
    """Conteo de autos por etapa del taller."""

    etapa: str
    cantidad: int
    color: str  # Para UI


class PiezasQueLlegan(BaseModel):
    """Piezas con compra en camino que llegan esta semana."""

    compra_id: int
    refaccion_nombre: str
    proveedor: str
    cantidad: int
    fecha_estimada_llegada: date
    orden_id: Optional[int] = None
    orden_numero: Optional[str] = None


class OrdenesEsperandoAutorizacion(BaseModel):
    """Órdenes que esperan autorización del admin."""

    orden_id: int
    orden_numero: str
    cliente: str
    vehiculo: str
    total_estimado: Decimal
    fecha_solicitud: datetime
    tipo_autorizacion: str  # "monto" | "entrega_saldo"


class ValorEnCustodia(BaseModel):
    """Valor total de vehículos en custodia."""

    valor: Decimal
    moneda: str = "MXN"
    cantidad_autos: int
    actualizado_en: datetime


class FacturadoSemana(BaseModel):
    """Facturado y pendiente de cobro de la semana actual."""

    facturado: Decimal
    pendiente_cobro: Decimal
    moneda: str = "MXN"
    semana_inicio: date
    semana_fin: date


class TiempoPromedioEtapa(BaseModel):
    """Tiempo promedio (horas) por etapa del taller."""

    etapa: str
    promedio_horas: float
    ordenes_calculadas: int


class SatisfaccionPromedio(BaseModel):
    """Satisfacción promedio de encuestas."""

    promedio: float
    total_encuestas: int
    insatisfechos: int  # calificacion <= 2


class DashboardPremiumOut(BaseModel):
    """Respuesta completa del Dashboard Premium (solo Admin)."""

    ocupacion: OcupacionTaller
    autos_por_etapa: List[AutosPorEtapa]
    piezas_que_llegan: List[PiezasQueLlegan]
    ordenes_esperando_autorizacion: List[OrdenesEsperandoAutorizacion]
    valor_en_custodia: ValorEnCustodia
    facturado_semana: FacturadoSemana
    tiempo_promedio_etapa: List[TiempoPromedioEtapa]
    satisfaccion: SatisfaccionPromedio
    actualizado_en: datetime


# ============================================================
# Ficha 360
# ============================================================

class EventoTimeline(BaseModel):
    """Evento en la línea de tiempo 360."""

    tipo: str  # orden, pago, poliza, recordatorio, foto, nota
    fecha: datetime
    titulo: str
    descripcion: Optional[str]
    icono: str
    color: str
    url: Optional[str] = None
    orden_id: Optional[int] = None


class Ficha360Cliente(BaseModel):
    """Ficha 360 del cliente."""

    cliente_id: int
    nombre: str
    categoria: str
    confidencial: bool
    telefono: Optional[str]
    correo: Optional[str]
    saldo_total: Decimal
    ordenes_activas: int
    ordenes_historicas: int
    timeline: List[EventoTimeline]


class Ficha360Vehiculo(BaseModel):
    """Ficha 360 del vehículo."""

    vehiculo_id: int
    placas: str
    marca: str
    modelo: str
    anio: int
    color: Optional[str]
    vin: Optional[str]
    kilometraje_actual: Optional[int]
    valor_aproximado: Optional[Decimal]
    ordenes_activas: int
    ordenes_historicas: int
    poliza_vigente: bool
    proximo_recordatorio: Optional[str]
    timeline: List[EventoTimeline]


# ============================================================
# Autos de Cortesía
# ============================================================

class AutoCortesiaCreate(BaseModel):
    """Alta de auto de cortesía (sin id: lo genera PostgreSQL)."""

    placas: str = Field(..., min_length=3, max_length=20)
    marca: str = Field(..., min_length=1, max_length=50)
    modelo: str = Field(..., min_length=1, max_length=50)
    anio: Optional[int] = Field(None, ge=1900, le=2100)
    color: Optional[str] = Field(None, max_length=30)
    kilometraje_actual: int = Field(0, ge=0)
    disponible: bool = True
    notas: Optional[str] = None

    @field_validator("placas", mode="before")
    @classmethod
    def _limpiar_placas(cls, valor: object) -> object:
        if isinstance(valor, str):
            return valor.strip().upper()
        return valor

    @field_validator("marca", "modelo", "color", "notas", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @field_validator("anio", mode="before")
    @classmethod
    def _anio_cero_a_none(cls, valor: object) -> object:
        if valor in (0, "0", ""):
            return None
        return valor

    @field_validator("disponible", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")


class AutoCortesiaOut(BaseModel):
    """Auto de cortesía en la flota."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    placas: str
    marca: str
    modelo: str
    anio: Optional[int]
    color: Optional[str]
    kilometraje_actual: int
    disponible: bool
    notas: Optional[str]
    prestamo_actual_id: Optional[int] = None


class PrestamoCortesiaOut(BaseModel):
    """Préstamo de auto de cortesía."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    auto_cortesia_id: int
    auto_placas: str
    auto_marca: str
    auto_modelo: str
    cliente_id: int
    cliente_nombre: str
    orden_id: Optional[int]
    fecha_salida: datetime
    fecha_regreso_estimada: Optional[datetime]
    fecha_regreso: Optional[datetime]
    km_salida: int
    km_regreso: Optional[int]
    km_recorridos: Optional[int]
    nivel_combustible_salida: Optional[int]
    nivel_combustible_regreso: Optional[int]
    danos_salida: Optional[str]
    danos_regreso: Optional[str]
    entregado_por_nombre: Optional[str]
    recibido_por_nombre: Optional[str]
    vencido: bool
    activo: bool


class PrestamoCreate(BaseModel):
    """Crear préstamo."""

    auto_cortesia_id: int = Field(..., gt=0)
    cliente_id: int = Field(..., gt=0)
    orden_id: Optional[int] = Field(None, gt=0)
    fecha_regreso_estimada: Optional[datetime] = None
    km_salida: int = Field(..., ge=0)
    nivel_combustible_salida: Optional[int] = Field(None, ge=0, le=100)
    danos_salida: Optional[str] = None

    @field_validator("danos_salida", mode="before")
    @classmethod
    def _limpiar_danos(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = valor.strip()
            return valor or None
        return valor


class PrestamoDevolucion(BaseModel):
    """Devolver préstamo."""

    km_regreso: int = Field(..., ge=0)
    nivel_combustible_regreso: Optional[int] = Field(None, ge=0, le=100)
    danos_regreso: Optional[str] = None

    @field_validator("danos_regreso", mode="before")
    @classmethod
    def _limpiar_danos(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = valor.strip()
            return valor or None
        return valor


# ============================================================
# Recordatorios y Encuestas
# ============================================================

class RecordatorioOut(BaseModel):
    """Recordatorio de mantenimiento."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vehiculo_id: int
    vehiculo_placas: str
    vehiculo_marca: str
    vehiculo_modelo: str
    servicio_id: Optional[int]
    servicio_nombre: Optional[str]
    descripcion: str
    fecha_objetivo: Optional[date]
    km_objetivo: Optional[int]
    cumplido: bool
    fecha_cumplido: Optional[datetime]
    dias_restantes: Optional[int]
    km_restantes: Optional[int]


class RecordatorioCreate(BaseModel):
    """Crear recordatorio."""

    vehiculo_id: int = Field(..., gt=0)
    servicio_id: Optional[int] = Field(None, gt=0)
    descripcion: str = Field(..., min_length=1, max_length=200)
    fecha_objetivo: Optional[date] = None
    km_objetivo: Optional[int] = Field(None, ge=0)

    @field_validator("descripcion", mode="before")
    @classmethod
    def _limpiar_descripcion(cls, valor: object) -> object:
        if isinstance(valor, str):
            return " ".join(valor.split())
        return valor

    @model_validator(mode="after")
    def _validar_objetivo(self) -> "RecordatorioCreate":
        if self.fecha_objetivo is None and self.km_objetivo is None:
            raise ValueError("Debe indicar al menos fecha_objetivo o km_objetivo")
        return self


class EncuestaOut(BaseModel):
    """Encuesta de satisfacción."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    orden_id: int
    orden_numero: str
    cliente: str
    vehiculo: str
    calificacion: int
    comentario: Optional[str]
    created_at: datetime


class EncuestaCreate(BaseModel):
    """Crear encuesta."""

    orden_id: int = Field(..., gt=0)
    calificacion: int = Field(..., ge=1, le=5)
    comentario: Optional[str] = None

    @field_validator("comentario", mode="before")
    @classmethod
    def _limpiar_comentario(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = valor.strip()
            return valor or None
        return valor


# ============================================================
# Reportes
# ============================================================

class ReporteIngresosMecanico(BaseModel):
    """Ingresos y horas por mecánico."""

    mecanico_id: int
    mecanico_nombre: str
    horas_trabajadas: float
    ordenes_atendidas: int
    ingreso_total: Decimal
    ingreso_piezas: Decimal
    ingreso_mano_obra: Decimal


class ReporteCargaTrabajo(BaseModel):
    """Carga de trabajo por mecánico."""

    mecanico_id: int
    mecanico_nombre: str
    ordenes_asignadas: int
    ordenes_en_progreso: int
    ordenes_terminadas_mes: int
    horas_totales: float


class ReporteOrdenesRetrasadas(BaseModel):
    """Órdenes con retraso."""

    orden_id: int
    orden_numero: str
    cliente: str
    vehiculo: str
    etapa_actual: str
    dias_en_etapa: int
    mecanico_nombre: Optional[str]


class ReportePiezasPorPedir(BaseModel):
    """Piezas que hay que pedir (stock <= 2)."""

    refaccion_id: int
    refaccion_nombre: str
    stock_actual: int
    proveedor_principal: Optional[str]
    tiempo_entrega_dias: Optional[int]
    ordenes_esperando: int


class ReporteMargenOrden(BaseModel):
    """Margen por orden."""

    orden_id: int
    orden_numero: str
    cliente: str
    ingreso_total: Decimal
    costo_refacciones: Decimal
    costo_mano_obra: Decimal
    margen_bruto: Decimal
    margen_porcentaje: float


class ReporteFiltros(BaseModel):
    """Filtros comunes para reportes."""

    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    mecanico_id: Optional[int] = None
    cliente_id: Optional[int] = None


class ExportRequest(BaseModel):
    """Solicitud de exportación."""

    tipo: str = Field(..., pattern="^(excel|pdf)$")
    reporte: str = Field(..., pattern="^(ingresos_mecanico|carga_trabajo|ordenes_retrasadas|piezas_por_pedir|margen_orden|valor_custodia)$")
    filtros: Optional[ReporteFiltros] = None