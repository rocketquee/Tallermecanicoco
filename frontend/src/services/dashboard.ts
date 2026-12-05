import type {
  AlertasOut,
  DashboardPremiumOut,
  Ficha360Cliente,
  Ficha360Vehiculo,
  AutoCortesia,
  PrestamoCortesia,
  PrestamoCreate,
  PrestamoDevolucion,
  Recordatorio,
  RecordatorioCreate,
  Encuesta,
  EncuestaCreate,
  ReporteIngresosMecanico,
  ReporteCargaTrabajo,
  ReporteOrdenesRetrasadas,
  ReportePiezasPorPedir,
  ReporteMargenOrden,
  ExportRequest,
} from '../types/dashboard'
import api from './api'

// ============================================================
// Alertas
// ============================================================

export async function obtenerAlertas(): Promise<AlertasOut> {
  const { data } = await api.get<AlertasOut>('/dashboard/alertas')
  return data
}

// ============================================================
// Dashboard Premium
// ============================================================

export async function obtenerDashboardPremium(): Promise<DashboardPremiumOut> {
  const { data } = await api.get<DashboardPremiumOut>('/dashboard/premium')
  return data
}

// ============================================================
// Ficha 360
// ============================================================

export async function obtenerFicha360Cliente(clienteId: number): Promise<Ficha360Cliente> {
  const { data } = await api.get<Ficha360Cliente>(`/dashboard/ficha360/cliente/${clienteId}`)
  return data
}

export async function obtenerFicha360Vehiculo(vehiculoId: number): Promise<Ficha360Vehiculo> {
  const { data } = await api.get<Ficha360Vehiculo>(`/dashboard/ficha360/vehiculo/${vehiculoId}`)
  return data
}

// ============================================================
// Autos de Cortesía
// ============================================================

export async function listarAutosCortesia(soloDisponibles = false): Promise<AutoCortesia[]> {
  const { data } = await api.get<AutoCortesia[]>('/dashboard/autos-cortesia', {
    params: { solo_disponibles: soloDisponibles },
  })
  return data
}

export async function crearAutoCortesia(auto: Partial<AutoCortesia>): Promise<AutoCortesia> {
  const { data } = await api.post<AutoCortesia>('/dashboard/autos-cortesia', auto)
  return data
}

export async function listarPrestamosCortesia(activos = true): Promise<PrestamoCortesia[]> {
  const { data } = await api.get<PrestamoCortesia[]>('/dashboard/prestamos-cortesia', {
    params: { activos },
  })
  return data
}

export async function crearPrestamoCortesia(payload: PrestamoCreate): Promise<PrestamoCortesia> {
  const { data } = await api.post<PrestamoCortesia>('/dashboard/prestamos-cortesia', payload)
  return data
}

export async function devolverPrestamoCortesia(
  prestamoId: number,
  payload: PrestamoDevolucion,
): Promise<PrestamoCortesia> {
  const { data } = await api.patch<PrestamoCortesia>(
    `/dashboard/prestamos-cortesia/${prestamoId}/devolver`,
    payload,
  )
  return data
}

// ============================================================
// Recordatorios
// ============================================================

export async function listarRecordatorios(proximosDias = 30): Promise<Recordatorio[]> {
  const { data } = await api.get<Recordatorio[]>('/dashboard/recordatorios', {
    params: { proximos_dias: proximosDias },
  })
  return data
}

export async function crearRecordatorio(payload: RecordatorioCreate): Promise<Recordatorio> {
  const { data } = await api.post<Recordatorio>('/dashboard/recordatorios', payload)
  return data
}

export async function cumplirRecordatorio(recordatorioId: number): Promise<Recordatorio> {
  const { data } = await api.patch<Recordatorio>(
    `/dashboard/recordatorios/${recordatorioId}/cumplir`,
  )
  return data
}

// ============================================================
// Encuestas
// ============================================================

export async function listarEncuestas(): Promise<Encuesta[]> {
  const { data } = await api.get<Encuesta[]>('/dashboard/encuestas')
  return data
}

export async function crearEncuesta(payload: EncuestaCreate): Promise<Encuesta> {
  const { data } = await api.post<Encuesta>('/dashboard/encuestas', payload)
  return data
}

// ============================================================
// Reportes
// ============================================================

export async function reporteIngresosMecanico(mes?: string): Promise<ReporteIngresosMecanico[]> {
  const { data } = await api.get<ReporteIngresosMecanico[]>('/reportes/ingresos-mecanico', {
    params: mes ? { mes } : {},
  })
  return data ?? []
}

export async function reporteCargaTrabajo(filtros?: object): Promise<ReporteCargaTrabajo[]> {
  const { data } = await api.get<ReporteCargaTrabajo[]>('/reportes/carga-trabajo', {
    params: filtros,
  })
  return data ?? []
}

export async function reporteOrdenesRetrasadas(): Promise<ReporteOrdenesRetrasadas[]> {
  const { data } = await api.get<ReporteOrdenesRetrasadas[]>('/reportes/ordenes-retrasadas')
  return data ?? []
}

export async function reportePiezasPorPedir(): Promise<ReportePiezasPorPedir[]> {
  const { data } = await api.get<ReportePiezasPorPedir[]>('/reportes/piezas-por-pedir')
  return data ?? []
}

export async function reporteMargenOrden(filtros?: object): Promise<ReporteMargenOrden[]> {
  const { data } = await api.get<ReporteMargenOrden[]>('/reportes/margen-orden', {
    params: filtros,
  })
  return data ?? []
}

export async function exportarReporte(
  payload: ExportRequest,
): Promise<Blob> {
  const { data } = await api.post<Blob>('/reportes/exportar', payload, {
    responseType: 'blob',
  })
  // El backend devuelve JSON {"error": "<mensaje exacto>"} (status 200) cuando
  // falla la generación del archivo. Detectarlo aquí evita descargar un
  // .xlsx/.pdf corrupto y permite mostrar la causa real al usuario.
  if (data instanceof Blob && data.type.includes('application/json')) {
    const texto = await data.text()
    let mensaje = 'Error al exportar el reporte'
    try {
      const cuerpo = JSON.parse(texto) as { error?: string; detail?: string }
      mensaje = cuerpo.error ?? cuerpo.detail ?? mensaje
    } catch {
      if (texto.trim()) mensaje = texto.trim()
    }
    throw new Error(mensaje)
  }
  return data
}

// Helper para descargar blob
export function descargarBlob(blob: Blob, nombreArchivo: string) {
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = nombreArchivo
  document.body.appendChild(a)
  a.click()
  window.URL.revokeObjectURL(url)
  document.body.removeChild(a)
}