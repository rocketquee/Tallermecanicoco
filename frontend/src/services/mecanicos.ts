import api from './api'
import type { Mecanico } from '../types/mecanicos'

export interface MecanicoPayload {
  nombre: string
  telefono?: string | null
  correo?: string | null
  especialidad?: string | null
  notas?: string | null
}

export type MecanicoUpdatePayload = Partial<MecanicoPayload> & { activo?: boolean }

export async function crearMecanico(payload: MecanicoPayload): Promise<Mecanico> {
  const { data } = await api.post<Mecanico>('/mecanicos', payload)
  return data
}

export async function actualizarMecanico(
  mecanicoId: number,
  payload: MecanicoUpdatePayload,
): Promise<Mecanico> {
  const { data } = await api.put<Mecanico>(`/mecanicos/${mecanicoId}`, payload)
  return data
}

/** Mecánicos vigentes para asignación de órdenes. */
export async function listarMecanicos(): Promise<Mecanico[]> {
  const { data } = await api.get<Mecanico[]>('/mecanicos')
  return data
}
