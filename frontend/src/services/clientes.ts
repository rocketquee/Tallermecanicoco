import type {
  CategoriaCliente,
  Cliente,
  ClienteConVehiculos,
  ClientePayload,
} from '../types/clientes'
import api from './api'

export interface FiltrosClientes {
  q?: string
  categoria?: CategoriaCliente
  incluir_inactivos?: boolean
  skip?: number
  limit?: number
}

export async function listarClientes(
  filtros: FiltrosClientes = {},
): Promise<Cliente[]> {
  const { data } = await api.get<Cliente[]>('/clientes', { params: filtros })
  return data
}

/**
 * Carga el directorio completo de clientes recorriendo la paginación del
 * backend (máximo 200 por página). Se usa en selectores donde el cliente debía
 * aparecer siempre, sin quedar fuera por el límite de la primera página.
 */
export async function listarTodosLosClientes(
  filtros: Omit<FiltrosClientes, 'skip' | 'limit'> = {},
): Promise<Cliente[]> {
  const tamanoPagina = 200
  const todos: Cliente[] = []
  let skip = 0

  while (true) {
    const pagina = await listarClientes({
      ...filtros,
      skip,
      limit: tamanoPagina,
    })
    todos.push(...pagina)

    if (pagina.length < tamanoPagina) {
      break
    }
    skip += tamanoPagina

    // Tope de seguridad para no quedar en un bucle infinito.
    if (skip >= 5000) {
      break
    }
  }

  return todos
}

export async function obtenerCliente(
  clienteId: number,
): Promise<ClienteConVehiculos> {
  const { data } = await api.get<ClienteConVehiculos>(`/clientes/${clienteId}`)
  return data
}

export async function crearCliente(
  payload: ClientePayload,
): Promise<Cliente> {
  // `activo` no forma parte del schema de alta; se omite para no enviar ruido.
  const datos = { ...payload }
  delete datos.activo
  const { data } = await api.post<Cliente>('/clientes', datos)
  return data
}

export async function actualizarCliente(
  clienteId: number,
  payload: ClientePayload,
): Promise<Cliente> {
  const { data } = await api.put<Cliente>(`/clientes/${clienteId}`, payload)
  return data
}
