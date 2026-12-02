/** Tipos para Dashboard Premium (Bloque 6 - Panel Premium Admin). */

// ============================================================
// Alertas
// ============================================================

export type PrioridadAlerta = 'alta' | 'media' | 'baja'
export type TipoAlerta =
  | 'orden_retrasada'
  | 'poliza_vence'
  | 'stock_bajo'
  | 'citas_hoy'
  | 'autorizacion_pendiente'
  | 'prestamo_vencido'
  | 'trabajo_retrasado'

export interface AlertaItem {
  tipo: TipoAlerta
  titulo: string
  descripcion: string
  prioridad: PrioridadAlerta
  entidad_tipo: string
  entidad_id: number
  fecha: string
  url?: string
}

export interface AlertasOut {
  alertas: AlertaItem[]
  total: number
  no_leidas: number
  actualizado_en: string
}

// ============================================================
// Dashboard Premium
// ============================================================

export interface OcupacionTaller {
  autos_dentro: number
  capacidad_maxima: number
  porcentaje: number
  alerta_lleno: boolean
}

export interface AutosPorEtapa {
  etapa: string
  cantidad: number
  color: string
}

export interface PiezasQueLlegan {
  compra_id: number
  refaccion_nombre: string
  proveedor: string
  cantidad: number
  fecha_estimada_llegada: string
  orden_id?: number
  orden_numero?: string
}

export interface OrdenesEsperandoAutorizacion {
  orden_id: number
  orden_numero: string
  cliente: string
  vehiculo: string
  total_estimado: string
  fecha_solicitud: string
  tipo_autorizacion: string
}

export interface ValorEnCustodia {
  valor: string
  moneda: string
  cantidad_autos: number
  actualizado_en: string
}

export interface FacturadoSemana {
  facturado: string
  pendiente_cobro: string
  moneda: string
  semana_inicio: string
  semana_fin: string
}

export interface TiempoPromedioEtapa {
  etapa: string
  promedio_horas: number
  ordenes_calculadas: number
}

export interface SatisfaccionPromedio {
  promedio: number
  total_encuestas: number
  insatisfechos: number
}

export interface DashboardPremiumOut {
  ocupacion: OcupacionTaller
  autos_por_etapa: AutosPorEtapa[]
  piezas_que_llegan: PiezasQueLlegan[]
  ordenes_esperando_autorizacion: OrdenesEsperandoAutorizacion[]
  valor_en_custodia: ValorEnCustodia
  facturado_semana: FacturadoSemana
  tiempo_promedio_etapa: TiempoPromedioEtapa[]
  satisfaccion: SatisfaccionPromedio
  actualizado_en: string
}

// ============================================================
// Ficha 360
// ============================================================

export type TipoEventoTimeline =
  | 'orden'
  | 'pago'
  | 'poliza'
  | 'recordatorio'
  | 'foto'
  | 'nota'

export interface EventoTimeline {
  tipo: TipoEventoTimeline
  fecha: string
  titulo: string
  descripcion?: string
  icono: string
  color: string
  url?: string
  orden_id?: number
}

export interface Ficha360Cliente {
  cliente_id: number
  nombre: string
  categoria: string
  confidencial: boolean
  telefono?: string
  correo?: string
  saldo_total: string
  ordenes_activas: number
  ordenes_historicas: number
  timeline: EventoTimeline[]
}

export interface Ficha360Vehiculo {
  vehiculo_id: number
  placas: string
  marca: string
  modelo: string
  anio: number
  color?: string
  vin?: string
  kilometraje_actual?: number
  valor_aproximado?: string
  ordenes_activas: number
  ordenes_historicas: number
  poliza_vigente: boolean
  proximo_recordatorio?: string
  timeline: EventoTimeline[]
}

// ============================================================
// Autos de Cortesía
// ============================================================

export interface AutoCortesia {
  id: number
  placas: string
  marca: string
  modelo: string
  anio?: number
  color?: string
  kilometraje_actual: number
  disponible: boolean
  notas?: string
  prestamo_actual_id?: number
}

export interface PrestamoCortesia {
  id: number
  auto_cortesia_id: number
  auto_placas: string
  auto_marca: string
  auto_modelo: string
  cliente_id: number
  cliente_nombre: string
  orden_id?: number
  fecha_salida: string
  fecha_regreso_estimada?: string
  fecha_regreso?: string
  km_salida: number
  km_regreso?: number
  km_recorridos?: number
  nivel_combustible_salida?: number
  nivel_combustible_regreso?: number
  danos_salida?: string
  danos_regreso?: string
  entregado_por_nombre?: string
  recibido_por_nombre?: string
  vencido: boolean
  activo: boolean
}

export interface PrestamoCreate {
  auto_cortesia_id: number
  cliente_id: number
  orden_id?: number
  fecha_regreso_estimada?: string
  km_salida: number
  nivel_combustible_salida?: number
  danos_salida?: string
}

export interface PrestamoDevolucion {
  km_regreso: number
  nivel_combustible_regreso?: number
  danos_regreso?: string
}

// ============================================================
// Recordatorios
// ============================================================

export interface Recordatorio {
  id: number
  vehiculo_id: number
  vehiculo_placas: string
  vehiculo_marca: string
  vehiculo_modelo: string
  servicio_id?: number
  servicio_nombre?: string
  descripcion: string
  fecha_objetivo?: string
  km_objetivo?: number
  cumplido: boolean
  fecha_cumplido?: string
  dias_restantes?: number
  km_restantes?: number
}

export interface RecordatorioCreate {
  vehiculo_id: number
  servicio_id?: number
  descripcion: string
  fecha_objetivo?: string
  km_objetivo?: number
}

// ============================================================
// Encuestas
// ============================================================

export interface Encuesta {
  id: number
  orden_id: number
  orden_numero: string
  cliente: string
  vehiculo: string
  calificacion: number
  comentario?: string
  created_at: string
}

export interface EncuestaCreate {
  orden_id: number
  calificacion: number
  comentario?: string
}

// ============================================================
// Reportes
// ============================================================

export interface ReporteIngresosMecanico {
  mecanico_id: number
  mecanico_nombre: string
  horas_trabajadas: number
  ordenes_atendidas: number
  ingreso_total: string
  ingreso_piezas: string
  ingreso_mano_obra: string
}

export interface ReporteCargaTrabajo {
  mecanico_id: number
  mecanico_nombre: string
  ordenes_asignadas: number
  ordenes_en_progreso: number
  ordenes_terminadas_mes: number
  horas_totales: number
}

export interface ReporteOrdenesRetrasadas {
  orden_id: number
  orden_numero: string
  cliente: string
  vehiculo: string
  etapa_actual: string
  dias_en_etapa: number
  mecanico_nombre?: string
}

export interface ReportePiezasPorPedir {
  refaccion_id: number
  refaccion_nombre: string
  stock_actual: number
  proveedor_principal?: string
  tiempo_entrega_dias?: number
  ordenes_esperando: number
}

export interface ReporteMargenOrden {
  orden_id: number
  orden_numero: string
  cliente: string
  ingreso_total: string
  costo_refacciones: string
  costo_mano_obra: string
  margen_bruto: string
  margen_porcentaje: number
}

export interface ReporteFiltros {
  fecha_desde?: string
  fecha_hasta?: string
  mecanico_id?: number
  cliente_id?: number
}

export type TipoExportacion = 'excel' | 'pdf'
export type TipoReporte =
  | 'ingresos_mecanico'
  | 'carga_trabajo'
  | 'ordenes_retrasadas'
  | 'piezas_por_pedir'
  | 'margen_orden'
  | 'valor_custodia'

export interface ExportRequest {
  tipo: TipoExportacion
  reporte: TipoReporte
  filtros?: ReporteFiltros
}