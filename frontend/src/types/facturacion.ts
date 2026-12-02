export type EstadoFactura = 'Borrador' | 'Timbrada' | 'Cancelada'

export interface Factura {
  id: number
  orden_id: number
  numero_factura: string | null
  subtotal: string
  iva: string
  total: string
  estado: EstadoFactura
  uuid_cfdi: string | null
  uso_cfdi: string | null
  forma_pago: string | null
  metodo_pago: 'PUE' | 'PPD' | null
  motivo_cancelacion: string | null
  cancelada_por: string | null
  fecha_cancelacion: string | null
  datos_cfdi: Record<string, unknown> | null
  created_at: string
  activo: boolean
  advertencia: string
}

export interface FacturaCreatePayload {
  uso_cfdi: string
  forma_pago: string
  metodo_pago: 'PUE' | 'PPD'
  acepta_demo: true
}

export interface ConfirmarTimbradoPayload {
  numero_factura: string
  uuid_cfdi: string
  fecha_timbrado: string
  rfc_pac: string
  no_certificado_sat: string
  sello_cfdi: string
  sello_sat: string
}

export interface AutorizacionSaldo {
  autorizacion_id: number
  orden_id: number
  estado: 'Aprobada'
  saldo: string
  aprobado_por: string
  fecha_resolucion: string
  mensaje: string
}
