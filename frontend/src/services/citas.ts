import type {
  CitaCancelar,
  CitaCreate,
  CitaOut,
  CitaUpdate,
  CitasConteoPorHora,
} from '../types/citas'
import type { CatalogoMarca, CatalogoModelo } from '../types/citas'
import api from './api'
import { listarMarcas, listarModelos } from './vehiculos'

export interface FiltrosCitas {
  desde?: string
  hasta?: string
  estado?: string
  cliente_id?: number
  vehiculo_id?: number
  incluir_inactivos?: boolean
  skip?: number
  limit?: number
}

/** Lista citas con filtros. */
export async function listarCitas(
  filtros: FiltrosCitas = {},
): Promise<CitaOut[]> {
  const { data } = await api.get<CitaOut[]>('/citas', { params: filtros })
  return data
}

/** Obtiene una cita por ID. */
export async function obtenerCita(citaId: number): Promise<CitaOut> {
  const { data } = await api.get<CitaOut>(`/citas/${citaId}`)
  return data
}

/** Crea una cita. Solo Admin/Recepción. */
export async function crearCita(payload: CitaCreate): Promise<CitaOut> {
  const { data } = await api.post<CitaOut>('/citas', payload)
  return data
}

/** Actualiza parcialmente una cita. Solo Admin/Recepción. */
export async function actualizarCita(citaId: number, payload: CitaUpdate): Promise<CitaOut> {
  const { data } = await api.put<CitaOut>(`/citas/${citaId}`, payload)
  return data
}

/** Cancela una cita con motivo obligatorio. Solo Admin/Recepción. */
export async function cancelarCita(citaId: number, payload: CitaCancelar): Promise<CitaOut> {
  const { data } = await api.post<CitaOut>(`/citas/${citaId}/cancelar`, payload)
  return data
}

/** Convierte una cita en orden de servicio. Solo Admin/Recepción. */
export async function convertirEnOrden(citaId: number): Promise<CitaOut> {
  const { data } = await api.post<CitaOut>(`/citas/${citaId}/convertir-en-orden`)
  return data
}

/** Conteo de citas por franja de 30 min para avisar saturación. */
export async function conteoPorFranja(params?: {
  desde?: string
  hasta?: string
}): Promise<CitasConteoPorHora[]> {
  const { data } = await api.get<CitasConteoPorHora[]>('/citas/conteo-por-franja', { params })
  return data
}

// Re-export catálogo de marcas y modelos
export { listarMarcas, listarModelos }
export type { CatalogoMarca, CatalogoModelo, CitaOut }