/** Tipos de cita según la respuesta real de /api/v1/citas. */

export type EstadoCita = 'Agendada' | 'Confirmada' | 'Cumplida' | 'No_asistio' | 'Cancelada'

export interface Cita {
  id: number
  cliente_id: number
  vehiculo_id: number
  fecha_hora: string
  duracion_min: number
  motivo: string | null
  servicio_id: number | null
  mecanico_id: number | null
  estado: EstadoCita
  recogida_domicilio: boolean
  direccion_recogida: string | null
  requiere_auto_cortesia: boolean
  notas: string | null
  creada_por: number | null
  orden_id: number | null
  created_at: string
  updated_at: string
  activo: boolean
}

export interface CitaOut extends Cita {
  cliente_nombre: string | null
  cliente_categoria: string | null
  vehiculo_placas: string | null
  vehiculo_marca: string | null
  vehiculo_modelo: string | null
  servicio_nombre: string | null
  mecanico_nombre: string | null
  creador_nombre: string | null
}

/** Catálogo de marcas (re-exportado desde vehiculos.ts para uso en citas). */
export type CatalogoMarca = {
  id: number
  nombre: string
  pais_origen: string | null
  es_lujo: boolean
  created_at: string
  updated_at: string
  activo: boolean
}

/** Catálogo de modelos (re-exportado desde vehiculos.ts para uso en citas). */
export type CatalogoModelo = {
  id: number
  marca_id: number
  nombre: string
  tipo_carroceria: string | null
  anio_inicio: number | null
  created_at: string
  updated_at: string
  activo: boolean
}

/** Cuerpo que acepta POST /api/v1/citas. */
export interface CitaCreate {
  cliente_id: number
  vehiculo_id: number
  fecha_hora: string // ISO 8601
  duracion_min: number
  motivo: string | null
  servicio_id?: number | null
  mecanico_id?: number | null
  estado?: EstadoCita
  recogida_domicilio?: boolean
  direccion_recogida?: string | null
  requiere_auto_cortesia?: boolean
  notas?: string | null
}

/** Cuerpo de PUT /api/v1/citas/{id}: actualización parcial. */
export interface CitaUpdate {
  cliente_id?: number
  vehiculo_id?: number
  fecha_hora?: string
  duracion_min?: number
  motivo?: string | null
  servicio_id?: number | null
  mecanico_id?: number | null
  estado?: EstadoCita
  recogida_domicilio?: boolean
  direccion_recogida?: string | null
  requiere_auto_cortesia?: boolean
  notas?: string | null
  activo?: boolean
}

/** Cuerpo de POST /api/v1/citas/{id}/cancelar. */
export interface CitaCancelar {
  motivo: string
}

/** Conteo de citas por franja de 30 min. */
export interface CitasConteoPorHora {
  fecha_hora: string
  total: number
  aviso_saturacion: boolean
}