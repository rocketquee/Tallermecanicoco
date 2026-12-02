import api from './api'
import type {
  AutorizacionSaldo,
  ConfirmarTimbradoPayload,
  Factura,
  FacturaCreatePayload,
} from '../types/facturacion'

export async function listarFacturas(): Promise<Factura[]> {
  const { data } = await api.get<Factura[]>('/facturas')
  return data
}

export async function facturarOrden(
  ordenId: number,
  payload: FacturaCreatePayload,
): Promise<Factura> {
  const { data } = await api.post<Factura>(`/facturas/orden/${ordenId}`, payload)
  return data
}

export async function autorizarEntregaSaldo(
  ordenId: number,
  motivo: string,
): Promise<AutorizacionSaldo> {
  const { data } = await api.post<AutorizacionSaldo>(
    `/facturas/orden/${ordenId}/autorizar-saldo`,
    { motivo },
  )
  return data
}

export async function confirmarTimbradoFactura(
  facturaId: number,
  payload: ConfirmarTimbradoPayload,
): Promise<Factura> {
  const { data } = await api.post<Factura>(
    `/facturas/${facturaId}/confirmar-timbrado`,
    payload,
  )
  return data
}

export async function cancelarFactura(
  facturaId: number,
  motivo: string,
): Promise<Factura> {
  const { data } = await api.post<Factura>(`/facturas/${facturaId}/cancelar`, { motivo })
  return data
}

async function descargar(
  facturaId: number,
  tipo: 'xml' | 'documento',
): Promise<void> {
  const { data } = await api.get<Blob>(`/facturas/${facturaId}/${tipo}`, {
    responseType: 'blob',
  })
  const url = URL.createObjectURL(data)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = `factura-demo-${facturaId}.${tipo === 'xml' ? 'xml' : 'html'}`
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  URL.revokeObjectURL(url)
}

export async function descargarXmlFactura(facturaId: number): Promise<void> {
  return descargar(facturaId, 'xml')
}

export async function descargarDocumentoFactura(facturaId: number): Promise<void> {
  return descargar(facturaId, 'documento')
}
