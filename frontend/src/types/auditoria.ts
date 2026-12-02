export interface BitacoraAsiento {
  id: number
  usuario_id: number
  usuario_nombre: string
  tabla_afectada: string
  registro_id: number
  accion: string
  detalle: string | null
  created_at: string
}

export interface MovimientoInventario {
  id: number
  refaccion_id: number
  refaccion_nombre: string
  tipo: 'Entrada' | 'Salida' | 'Ajuste'
  cantidad: number
  motivo: string | null
  usuario: string | null
  created_at: string
}

export interface HistorialEtapa {
  id: number
  etapa_anterior: string | null
  etapa_nueva: string
  usuario_id: number
  usuario_nombre: string
  created_at: string
}
