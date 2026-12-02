import type {
  Inspeccion,
  InspeccionMultipuntoPayload,
  InspeccionRecepcionPayload,
  PlantillaPunto,
  RecomendacionUrgente,
} from '../types/inspecciones';
import api from './api';

/** Lista las inspecciones (Recepción y Multipunto) de una orden. */
export async function listarInspecciones(ordenId: number): Promise<Inspeccion[]> {
  const { data } = await api.get<Inspeccion[]>(`/ordenes/${ordenId}/inspecciones`);
  return data;
}

/** Obtiene la plantilla de puntos para un tipo de inspección. */
export async function obtenerPlantilla(
  ordenId: number,
  tipo: 'Recepcion' | 'Multipunto',
): Promise<PlantillaPunto[]> {
  const { data } = await api.get<PlantillaPunto[]>(`/ordenes/${ordenId}/inspecciones/plantilla/${tipo}`);
  return data;
}

/** Crea o actualiza la inspección de Recepción. */
export async function upsertInspeccionRecepcion(
  ordenId: number,
  payload: InspeccionRecepcionPayload,
): Promise<Inspeccion> {
  const { data } = await api.put<Inspeccion>(`/ordenes/${ordenId}/inspecciones/Recepcion`, payload);
  return data;
}

/** Crea o actualiza la inspección Multipunto. */
export async function upsertInspeccionMultipunto(
  ordenId: number,
  payload: InspeccionMultipuntoPayload,
): Promise<Inspeccion> {
  const { data } = await api.put<Inspeccion>(`/ordenes/${ordenId}/inspecciones/Multipunto`, payload);
  return data;
}

/** Obtiene recomendaciones urgentes (puntos en estado Urgente) - solo Admin. */
export async function obtenerRecomendacionesUrgentes(ordenId: number): Promise<RecomendacionUrgente[]> {
  const { data } = await api.get<RecomendacionUrgente[]>(`/ordenes/${ordenId}/recomendaciones-urgentes`);
  return data;
}