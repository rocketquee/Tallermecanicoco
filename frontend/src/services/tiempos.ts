import type { TiempoAbierto, TiempoTrabajo, TiempoTrabajoIniciarPayload } from '../types/tiempos';
import api from './api';

/** Lista los registros de tiempo de una orden. */
export async function listarTiempos(
  ordenId: number,
  soloActivos = true,
): Promise<TiempoTrabajo[]> {
  const { data } = await api.get<TiempoTrabajo[]>(`/ordenes/${ordenId}/tiempos`, {
    params: { solo_activos: soloActivos },
  });
  return data;
}

/** Inicia un cronómetro en una orden. */
export async function iniciarTiempo(
  ordenId: number,
  payload: TiempoTrabajoIniciarPayload,
): Promise<TiempoTrabajo> {
  const { data } = await api.post<TiempoTrabajo>(`/ordenes/${ordenId}/tiempo/iniciar`, payload);
  return data;
}

/** Detiene el cronómetro abierto del mecánico actual. */
export async function detenerTiempo(): Promise<TiempoTrabajo> {
  const { data } = await api.post<TiempoTrabajo>('/ordenes/tiempo/detener', {});
  return data;
}

/** Obtiene el cronómetro abierto del mecánico actual. */
export async function obtenerTiempoAbierto(): Promise<TiempoAbierto> {
  const { data } = await api.get<TiempoAbierto>('/ordenes/tiempo/abierto');
  return data;
}