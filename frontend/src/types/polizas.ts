export interface Poliza {
  id: number
  vehiculo_id: number
  vehiculo_placas: string
  aseguradora: string
  numero_poliza: string
  vigencia_inicio: string
  vigencia_fin: string
  cobertura: string | null
  activo: boolean
  created_at: string
}

export interface PolizaPayload {
  vehiculo_id: number
  aseguradora: string
  numero_poliza: string
  vigencia_inicio: string
  vigencia_fin: string
  cobertura?: string | null
}

export type PolizaUpdatePayload = Partial<PolizaPayload> & { activo?: boolean }
