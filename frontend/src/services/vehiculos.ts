import type {
  CatalogoMarca,
  CatalogoModelo,
  Vehiculo,
  VehiculoEditableMecanico,
  VehiculoMecanicoPayload,
  VehiculoPayload,
  VehiculoUpdatePayload,
} from '../types/vehiculos'
import api from './api'

// Re-export types para uso en componentes
export type {
  CatalogoMarca,
  CatalogoModelo,
  VehiculoPayload,
  VehiculoUpdatePayload,
  VehiculoMecanicoPayload,
  VehiculoEditableMecanico,
}

export interface FiltrosVehiculos {
  cliente_id?: number
  q?: string
  incluir_inactivos?: boolean
  skip?: number
  limit?: number
}

/** Lista los vehiculos del taller; el backend busca por placas, marca o modelo. */
export async function listarVehiculos(
  filtros: FiltrosVehiculos = {},
): Promise<Vehiculo[]> {
  const { data } = await api.get<Vehiculo[]>('/vehiculos', { params: filtros })
  return data
}

/**
 * Carga el catalogo completo de vehiculos recorriendo la paginacion del
 * backend. Se usa en selectores para que ningun vehiculo quede fuera por el
 * limite de la primera pagina.
 */
export async function listarTodosLosVehiculos(
  filtros: Omit<FiltrosVehiculos, 'skip' | 'limit'> = {},
): Promise<Vehiculo[]> {
  const tamanoPagina = 200
  const todos: Vehiculo[] = []
  let skip = 0

  while (true) {
    const pagina = await listarVehiculos({
      ...filtros,
      skip,
      limit: tamanoPagina,
    })
    todos.push(...pagina)

    if (pagina.length < tamanoPagina) {
      break
    }
    skip += tamanoPagina

    if (skip >= 5000) {
      break
    }
  }

  return todos
}

/** Registra un vehiculo. Solo Administrador y Recepcion. */
export async function crearVehiculo(
  payload: VehiculoPayload,
): Promise<Vehiculo> {
  const { data } = await api.post<Vehiculo>('/vehiculos', payload)
  return data
}

/** Actualiza parcialmente un vehiculo. Solo Administrador y Recepcion. */
export async function actualizarVehiculo(
  vehiculoId: number,
  payload: VehiculoUpdatePayload,
): Promise<Vehiculo> {
  const { data } = await api.put<Vehiculo>(
    `/vehiculos/${vehiculoId}`,
    payload,
  )
  return data
}

/** Actualiza solo la ficha técnica (Mecánico). Solo Mecánico en sus órdenes. */
export async function actualizarFichaTecnicaMecanico(
  vehiculoId: number,
  payload: VehiculoMecanicoPayload,
): Promise<Vehiculo> {
  const { data } = await api.patch<Vehiculo>(
    `/vehiculos/${vehiculoId}/tecnico`,
    payload,
  )
  return data
}

/** Obtiene los campos editables por el Mecánico en este vehiculo. */
export async function obtenerCamposEditablesMecanico(
  vehiculoId: number,
): Promise<VehiculoEditableMecanico> {
  const { data } = await api.get<VehiculoEditableMecanico>(
    `/vehiculos/${vehiculoId}/editable-mecanico`
  )
  return data
}

/** Catálogo de marcas (GET /api/v1/catalogo/marcas). */
export async function listarMarcas(params?: {
  solo_activas?: boolean
  solo_lujo?: boolean
  skip?: number
  limit?: number
}): Promise<CatalogoMarca[]> {
  const { data } = await api.get<CatalogoMarca[]>('/catalogo/marcas', {
    params,
  })
  return data
}

/** Catálogo de modelos filtrado por marca (GET /api/v1/catalogo/modelos?marca_id=). */
export async function listarModelos(params?: {
  marca_id?: number
  solo_activos?: boolean
  skip?: number
  limit?: number
}): Promise<CatalogoModelo[]> {
  const { data } = await api.get<CatalogoModelo[]>('/catalogo/modelos', {
    params,
  })
  return data
}
