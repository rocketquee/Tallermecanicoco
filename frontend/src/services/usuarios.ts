import type { UsuarioSistema } from '../types/usuarios'
import api from './api'

/** Lista los usuarios del sistema. Solo disponible para Administrador. */
export async function listarUsuarios(): Promise<UsuarioSistema[]> {
  const { data } = await api.get<UsuarioSistema[]>('/usuarios')
  return data
}

export interface UsuarioCreatePayload {
  nombre: string
  correo: string
  password: string
  rol: UsuarioSistema['rol']
  mecanico_id?: number | null
}

export type UsuarioUpdatePayload = Partial<Omit<UsuarioCreatePayload, 'password'>> & {
  activo?: boolean
}

/** Crea una cuenta con contraseña cifrada en el backend. */
export async function crearUsuario(payload: UsuarioCreatePayload): Promise<UsuarioSistema> {
  const { data } = await api.post<UsuarioSistema>('/usuarios', payload)
  return data
}

/** Edita rol, datos, vínculo o estado lógico de una cuenta. */
export async function actualizarUsuario(
  usuarioId: number,
  payload: UsuarioUpdatePayload,
): Promise<UsuarioSistema> {
  const { data } = await api.put<UsuarioSistema>(`/usuarios/${usuarioId}`, payload)
  return data
}

/** Define una contraseña nueva para el usuario indicado. */
export async function restablecerPassword(
  usuarioId: number,
  password: string,
): Promise<UsuarioSistema> {
  const { data } = await api.post<UsuarioSistema>(
    `/usuarios/${usuarioId}/restablecer-password`,
    { password },
  )
  return data
}
