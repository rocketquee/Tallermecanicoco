import api from './api'
import type { Parametro, ParametroUpdatePayload } from '../types/parametros'

export async function listarParametros(): Promise<Parametro[]> {
  const { data } = await api.get<Parametro[]>('/parametros')
  return data
}

export async function actualizarParametro(
  parametroId: number,
  payload: ParametroUpdatePayload,
): Promise<Parametro> {
  const { data } = await api.put<Parametro>(`/parametros/${parametroId}`, payload)
  return data
}
