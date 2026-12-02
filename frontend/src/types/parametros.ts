export interface Parametro {
  id: number
  clave: string
  valor: string
  descripcion: string | null
  activo: boolean
}

export interface ParametroUpdatePayload {
  valor: string
  descripcion?: string | null
}
