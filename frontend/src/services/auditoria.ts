import api from './api'
import type { BitacoraAsiento, HistorialEtapa, MovimientoInventario } from '../types/auditoria'

export async function listarBitacora(tabla?: string): Promise<BitacoraAsiento[]> {
  const { data } = await api.get<BitacoraAsiento[]>('/auditoria/bitacora', {
    params: { tabla: tabla || undefined, limit: 200 },
  })
  return data
}

export async function listarMovimientosInventario(
  refaccionId?: number,
): Promise<MovimientoInventario[]> {
  const { data } = await api.get<MovimientoInventario[]>('/auditoria/movimientos-inventario', {
    params: { refaccion_id: refaccionId || undefined, limit: 200 },
  })
  return data
}

export async function listarHistorialOrden(ordenId: number): Promise<HistorialEtapa[]> {
  const { data } = await api.get<HistorialEtapa[]>(`/auditoria/ordenes/${ordenId}/historial`)
  return data
}
