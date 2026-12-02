/** Servicio de mano de obra tal como lo devuelve GET /api/v1/servicios. */

export interface ServicioAdmin {
  id: number
  nombre: string
  descripcion: string | null
  precio_mano_obra: string
  duracion_estimada_horas: string | null
  clave_prod_serv: string | null
  clave_unidad: string | null
  activo: boolean
}

export interface ServicioPayload {
  nombre: string
  descripcion?: string | null
  precio_mano_obra: number
  duracion_estimada_horas?: number | null
  clave_prod_serv?: string | null
  clave_unidad?: string | null
}

export type ServicioUpdatePayload = Partial<ServicioPayload> & { activo?: boolean }

export interface ServicioDisponible {
  id: number
  nombre: string
  descripcion: string | null
  /** Decimal serializado como texto por el backend. */
  duracion_estimada_horas: string | null
  activo: boolean
}
