/** Tipos para fotos del vehículo (Bloque 5 - Fotos). */

export type EtapaFoto = 'Ingreso' | 'Proceso' | 'Entrega';
export type OrigenFoto = 'App' | 'Camara_Celular' | 'WhatsApp';

export const ETAPAS_FOTO: ReadonlyArray<{
  valor: EtapaFoto;
  etiqueta: string;
  icono: string;
  color: string;
}> = [
  { valor: 'Ingreso', etiqueta: 'Ingreso', icono: '📥', color: 'bg-sky-500' },
  { valor: 'Proceso', etiqueta: 'Proceso', icono: '🔧', color: 'bg-amber-500' },
  { valor: 'Entrega', etiqueta: 'Entrega', icono: '📤', color: 'bg-emerald-500' },
];

export function getEtapaFotoInfo(etapa: EtapaFoto) {
  return ETAPAS_FOTO.find((e) => e.valor === etapa) ?? ETAPAS_FOTO[0];
}

export interface FotoVehiculo {
  id: number;
  orden_id: number;
  url_foto: string; // URL firmada
  etapa: EtapaFoto;
  firma_conformidad: boolean;
  descripcion: string | null;
  zona: string | null;
  origen: OrigenFoto;
  subida_por: number | null;
  mime_type: string | null;
  tamano_bytes: number | null;
  sha256: string | null;
  whatsapp_message_id: string | null;
  tomada_en: string | null;
  created_at: string;
  updated_at: string;
  activo: boolean;
}

export interface FotoVehiculoPayload {
  etapa: EtapaFoto;
  descripcion?: string | null;
  zona?: string | null;
  origen?: OrigenFoto;
  firma_conformidad?: boolean;
}

export interface FotosBatchUploadOut {
  subidas: FotoVehiculo[];
  errores: string[];
  total_subidas: number;
  total_errores: number;
}