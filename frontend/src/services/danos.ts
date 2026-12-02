import type { DanoVehiculo, DanoVehiculoPayload, DanoVehiculoUpdatePayload } from '../types/danos';
import api from './api';

/** Lista los daños de una orden. */
export async function listarDanos(
  ordenId: number,
  soloActivos = true,
): Promise<DanoVehiculo[]> {
  const { data } = await api.get<DanoVehiculo[]>(`/ordenes/${ordenId}/danos`, {
    params: { solo_activos: soloActivos },
  });
  return data;
}

/** Registra un nuevo daño. */
export async function crearDano(
  ordenId: number,
  payload: DanoVehiculoPayload,
): Promise<DanoVehiculo> {
  const { data } = await api.post<DanoVehiculo>(`/ordenes/${ordenId}/danos`, payload);
  return data;
}

/** Actualiza un daño (parcial). */
export async function actualizarDano(
  ordenId: number,
  danoId: number,
  payload: DanoVehiculoUpdatePayload,
): Promise<DanoVehiculo> {
  const { data } = await api.patch<DanoVehiculo>(`/ordenes/${ordenId}/danos/${danoId}`, payload);
  return data;
}