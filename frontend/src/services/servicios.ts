import api from './api'
import type { ServicioAdmin, ServicioDisponible, ServicioPayload, ServicioUpdatePayload } from '../types/servicios'

export interface FiltrosServicios {
  busqueda?: string
  limit?: number
}

/**
 * Catálogo de mano de obra vigente para elegir el servicio realizado.
 * No incluye precios: el backend los resuelve al registrar el avance.
 */
export async function listarServicios(
  filtros: FiltrosServicios = {},
): Promise<ServicioDisponible[]> {
  const { data } = await api.get<ServicioDisponible[]>('/servicios', {
    params: { limit: 200, ...filtros },
  })
  return data
}

export async function listarServiciosAdmin(): Promise<ServicioAdmin[]> {
  const { data } = await api.get<ServicioAdmin[]>('/servicios/admin')
  return data
}

export async function crearServicio(payload: ServicioPayload): Promise<ServicioAdmin> {
  const { data } = await api.post<ServicioAdmin>('/servicios', payload)
  return data
}

export async function actualizarServicio(
  servicioId: number,
  payload: ServicioUpdatePayload,
): Promise<ServicioAdmin> {
  const { data } = await api.put<ServicioAdmin>(`/servicios/${servicioId}`, payload)
  return data
}
