import api from './api'
import type { Compra, CompraPayload, EstadoCompra } from '../types/proveedores'

export interface FiltrosCompras {
  estado?: EstadoCompra
  proveedorId?: number
  limit?: number
}

/**
 * Órdenes de compra registradas, de la más reciente a la más antigua.
 * Solo Administrador: incluye importes (SEG-02).
 */
export async function listarCompras(
  filtros: FiltrosCompras = {},
): Promise<Compra[]> {
  const { data } = await api.get<Compra[]>('/compras', {
    params: {
      estado: filtros.estado || undefined,
      proveedor_id: filtros.proveedorId || undefined,
      limit: filtros.limit ?? 200,
    },
  })
  return data
}

/**
 * Registra una compra en estado Borrador. El backend calcula los totales y la
 * fecha estimada de llegada con el tiempo de entrega del proveedor.
 * Solo Administrador.
 */
export async function crearCompra(payload: CompraPayload): Promise<Compra> {
  const { data } = await api.post<Compra>('/compras', payload)
  return data
}

/** Crea un borrador desde una alerta con el proveedor habitual. */
export async function crearCompraDesdeAlerta(payload: {
  refaccion_id: number
  cantidad: number
  tipo_cambio?: number
  orden_id?: number
  fecha_estimada_llegada?: string
}): Promise<Compra> {
  const { data } = await api.post<Compra>('/compras/desde-alerta', payload)
  return data
}

async function cambiarEstadoCompra(
  compraId: number,
  accion: 'aprobar' | 'enviar' | 'recibir',
): Promise<Compra> {
  const { data } = await api.post<Compra>(`/compras/${compraId}/${accion}`)
  return data
}

/** Aprueba un borrador; guarda usuario, fecha y bitácora. */
export async function aprobarCompra(compraId: number): Promise<Compra> {
  return cambiarEstadoCompra(compraId, 'aprobar')
}

/** Envía al proveedor, validando aprobación y anticipo cuando aplica. */
export async function enviarCompra(compraId: number): Promise<Compra> {
  return cambiarEstadoCompra(compraId, 'enviar')
}

/** Recibe mercancía y suma inventario una sola vez. */
export async function recibirCompra(compraId: number): Promise<Compra> {
  return cambiarEstadoCompra(compraId, 'recibir')
}
