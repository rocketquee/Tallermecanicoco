import type { NotaOrden, NotaOrdenPayload } from '../types/notas';
import api from './api';

/** Lista las notas de una orden (filtradas por visibilidad según rol). */
export async function listarNotas(
  ordenId: number,
  soloActivas = true,
): Promise<NotaOrden[]> {
  const { data } = await api.get<NotaOrden[]>(`/ordenes/${ordenId}/notas`, {
    params: { solo_activas: soloActivas },
  });
  return data;
}

/** Crea una nota interna en una orden. */
export async function crearNota(
  ordenId: number,
  payload: NotaOrdenPayload,
): Promise<NotaOrden> {
  const { data } = await api.post<NotaOrden>(`/ordenes/${ordenId}/notas`, payload);
  return data;
}