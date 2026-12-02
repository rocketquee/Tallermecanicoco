import api from './api'
import type { Poliza, PolizaPayload, PolizaUpdatePayload } from '../types/polizas'

export async function listarPolizas(vehiculoId?: number): Promise<Poliza[]> {
  const { data } = await api.get<Poliza[]>('/polizas', {
    params: { vehiculo_id: vehiculoId || undefined },
  })
  return data
}

export async function crearPoliza(payload: PolizaPayload): Promise<Poliza> {
  const { data } = await api.post<Poliza>('/polizas', payload)
  return data
}

export async function actualizarPoliza(
  polizaId: number,
  payload: PolizaUpdatePayload,
): Promise<Poliza> {
  const { data } = await api.put<Poliza>(`/polizas/${polizaId}`, payload)
  return data
}
