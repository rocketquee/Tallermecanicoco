import type {
  AvanceMecanicoPayload,
  EstadoOrden,
  Orden,
  OrdenDetalle,
} from '../types/ordenes'
import api from './api'

export interface FiltrosOrdenes {
  q?: string
  estado?: EstadoOrden
  cliente_id?: number
  mecanico_id?: number
  incluir_inactivos?: boolean
  skip?: number
  limit?: number
}

/** Cuerpo de POST /api/v1/ordenes. El alta siempre nace en estado Recibido. */
export interface OrdenCreadaPayload {
  cliente_id: number
  vehiculo_id: number
  mecanico_id?: number | null
  falla_reportada?: string | null
}

/** Lista las ordenes visibles para el usuario autenticado. */
export async function listarOrdenes(
  filtros: FiltrosOrdenes = {},
): Promise<Orden[]> {
  const { data } = await api.get<Orden[]>('/ordenes', { params: filtros })
  return data
}

/**
 * Carga todas las ordenes visibles recorriendo la paginacion del backend
 * (maximo 200 por pagina). Antes las pantallas pedian solo 100 y las ordenes
 * mas antiguas quedaban fuera del listado y de la busqueda.
 */
export async function listarTodasLasOrdenes(
  filtros: Omit<FiltrosOrdenes, 'skip' | 'limit'> = {},
): Promise<Orden[]> {
  const tamanoPagina = 200
  const todas: Orden[] = []
  let skip = 0

  while (true) {
    const pagina = await listarOrdenes({
      ...filtros,
      skip,
      limit: tamanoPagina,
    })
    todas.push(...pagina)

    if (pagina.length < tamanoPagina) {
      break
    }
    skip += tamanoPagina

    // Tope de seguridad para no quedar en un bucle infinito.
    if (skip >= 5000) {
      break
    }
  }

  return todas
}

/** Registra una orden nueva. Solo Administrador y Recepción. */
export async function crearOrden(
  payload: OrdenCreadaPayload,
): Promise<Orden> {
  const { data } = await api.post<Orden>('/ordenes', payload)
  return data
}

/** Mueve la orden a la siguiente etapa. Solo Administrador y Mecanico. */
export async function avanzarEtapa(ordenId: number): Promise<Orden> {
  const { data } = await api.post<Orden>(`/ordenes/${ordenId}/avanzar-etapa`)
  return data
}

/** Edita falla y equipo de mecánicos en una sola transacción. */
export async function actualizarOrden(
  ordenId: number,
  payload: { falla_reportada?: string | null; mecanico_ids?: number[] },
): Promise<OrdenDetalle> {
  const { data } = await api.put<OrdenDetalle>(`/ordenes/${ordenId}`, payload)
  return data
}

/** Cancela una orden con motivo, sin borrar su historial. Solo Administrador. */
export async function cancelarOrden(
  ordenId: number,
  motivo: string,
): Promise<Orden> {
  const { data } = await api.post<Orden>(`/ordenes/${ordenId}/cancelar`, { motivo })
  return data
}

/** Detalle completo de una orden (cliente, vehiculo, conceptos y totales). */
export async function obtenerOrden(ordenId: number): Promise<OrdenDetalle> {
  const { data } = await api.get<OrdenDetalle>(`/ordenes/${ordenId}`)
  return data
}

/**
 * Guarda en una sola operación el diagnóstico, las refacciones usadas y la
 * nueva etapa. El backend descuenta inventario, recalcula totales y audita.
 */
export async function registrarAvance(
  ordenId: number,
  payload: AvanceMecanicoPayload,
): Promise<OrdenDetalle> {
  const { data } = await api.post<OrdenDetalle>(
    `/ordenes/${ordenId}/registrar-avance`,
    payload,
  )
  return data
}
