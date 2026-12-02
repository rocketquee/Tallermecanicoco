/** Tipos de vehiculo segun la respuesta real de /api/v1/vehiculos (incluye Bloque 12 ficha técnica). */

export type TipoCarroceria =
  | 'Sedan'
  | 'Coupe'
  | 'Convertible'
  | 'SUV'
  | 'Hatchback'
  | 'Deportivo'
  | 'Hipercar'
  | 'Pickup'
  | 'Otro'
export type TipoCombustible =
  | 'Gasolina'
  | 'Diesel'
  | 'Hibrido'
  | 'Hibrido_Enchufable'
  | 'Electrico'
export type TipoTransmision = 'Automatica' | 'Manual' | 'Doble_Embrague' | 'CVT'
export type TipoTraccion = 'Delantera' | 'Trasera' | 'Integral'

export interface Vehiculo {
  id: number
  cliente_id: number
  /** ID del modelo en catálogo (Bloque 12) */
  modelo_id: number | null
  placas: string
  vin: string | null
  marca: string
  modelo: string
  version: string | null
  anio: number
  color: string | null
  kilometraje_entrada: number | null
  /** Decimal serializado como texto; null para el rol Mecanico. */
  valor_aproximado: string | null

  // --- Ficha técnica (Bloque 12, todas opcionales) ---
  tipo_carroceria: TipoCarroceria | null
  combustible: TipoCombustible | null
  transmision: TipoTransmision | null
  traccion: TipoTraccion | null
  motor: string | null
  cilindros: number | null
  potencia_hp: number | null
  numero_motor: string | null
  color_interior: string | null
  numero_puertas: number | null
  ultimo_servicio_km: number | null
  notas_tecnicas: string | null

  created_at: string
  updated_at: string
  activo: boolean
}

/** Cuerpo que acepta POST /api/v1/vehiculos. */
export interface VehiculoPayload {
  cliente_id: number
  modelo_id: number | null
  placas: string
  vin: string | null
  marca: string
  modelo: string
  version: string | null
  anio: number
  color: string | null
  kilometraje_entrada: number | null
  valor_aproximado: number | null

  // Ficha técnica (opcional en alta)
  tipo_carroceria: TipoCarroceria | null
  combustible: TipoCombustible | null
  transmision: TipoTransmision | null
  traccion: TipoTraccion | null
  motor: string | null
  cilindros: number | null
  potencia_hp: number | null
  numero_motor: string | null
  color_interior: string | null
  numero_puertas: number | null
  ultimo_servicio_km: number | null
  notas_tecnicas: string | null
}

/** Cuerpo de PUT /api/v1/vehiculos/{id}: actualización parcial (Admin/Recepcion). */
export type VehiculoUpdatePayload = Partial<VehiculoPayload> & {
  activo?: boolean
}

/** Cuerpo de PATCH /api/v1/vehiculos/{id}/tecnico: solo campos que el Mecánico puede editar. */
export interface VehiculoMecanicoPayload {
  motor?: string | null
  transmision?: TipoTransmision | null
  traccion?: TipoTraccion | null
  combustible?: TipoCombustible | null
  color_interior?: string | null
  notas_tecnicas?: string | null
  kilometraje_entrada?: number | null
}

/** Respuesta de GET /api/v1/vehiculos/{id}/editable-mecanico. */
export interface VehiculoEditableMecanico {
  motor: string | null
  transmision: TipoTransmision | null
  traccion: TipoTraccion | null
  combustible: TipoCombustible | null
  color_interior: string | null
  notas_tecnicas: string | null
  kilometraje_entrada: number | null
}

/** Catálogo de marcas (GET /api/v1/catalogo/marcas). */
export interface CatalogoMarca {
  id: number
  nombre: string
  pais_origen: string | null
  es_lujo: boolean
  created_at: string
  updated_at: string
  activo: boolean
}

/** Catálogo de modelos (GET /api/v1/catalogo/modelos). */
export interface CatalogoModelo {
  id: number
  marca_id: number
  nombre: string
  tipo_carroceria: TipoCarroceria | null
  anio_inicio: number | null
  created_at: string
  updated_at: string
  activo: boolean
}
