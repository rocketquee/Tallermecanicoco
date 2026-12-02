import type {
  FotoVehiculo,
  FotoVehiculoPayload,
  EtapaFoto,
} from '../types/fotos';
import type { FotosBatchUploadOut } from '../types/fotos';
import api from './api';

/** Sube múltiples fotos a una orden. */
export async function subirFotos(
  ordenId: number,
  archivos: File[],
  payload: FotoVehiculoPayload,
): Promise<FotosBatchUploadOut> {
  const formData = new FormData();

  // Agregar archivos
  for (const archivo of archivos) {
    formData.append('fotos', archivo);
  }

  // Agregar campos del payload
  formData.append('etapa', payload.etapa);
  if (payload.descripcion) formData.append('descripcion', payload.descripcion);
  if (payload.zona) formData.append('zona', payload.zona);
  if (payload.origen) formData.append('origen', payload.origen);
  if (payload.firma_conformidad !== undefined) {
    formData.append('firma_conformidad', String(payload.firma_conformidad));
  }

  const { data } = await api.post<FotosBatchUploadOut>(
    `/ordenes/${ordenId}/fotos`,
    formData,
    {
      headers: { 'Content-Type': 'multipart/form-data' },
    },
  );
  return data;
}

/** Lista las fotos de una orden. */
export async function listarFotos(
  ordenId: number,
  etapa?: EtapaFoto,
  soloActivas = true,
): Promise<FotoVehiculo[]> {
  const { data } = await api.get<FotoVehiculo[]>(`/ordenes/${ordenId}/fotos`, {
    params: { etapa, solo_activas: soloActivas },
  });
  return data;
}

/** Obtiene una foto individual. */
export async function obtenerFoto(
  ordenId: number,
  fotoId: number,
): Promise<FotoVehiculo> {
  const { data } = await api.get<FotoVehiculo>(`/ordenes/${ordenId}/fotos/${fotoId}`);
  return data;
}

/** Actualiza metadatos de una foto (solo Admin). */
export async function actualizarFoto(
  ordenId: number,
  fotoId: number,
  payload: Partial<FotoVehiculoPayload>,
): Promise<FotoVehiculo> {
  const { data } = await api.patch<FotoVehiculo>(
    `/ordenes/${ordenId}/fotos/${fotoId}`,
    payload,
  );
  return data;
}

/** Da de baja lógica una foto (solo Admin). */
export async function eliminarFoto(
  ordenId: number,
  fotoId: number,
  motivo: string,
): Promise<void> {
  await api.delete(`/ordenes/${ordenId}/fotos/${fotoId}`, {
    params: { motivo },
  });
}