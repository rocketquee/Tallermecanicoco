/** Tipos para daños del vehículo (Bloque 4 - Mecánico). */

export const ZONAS_DANO: readonly string[] = [
  'frente',
  'costado izq.',
  'costado der.',
  'atrás',
  'techo',
  'rines',
  'interior',
] as const;

export const TIPOS_DANO: readonly string[] = [
  'rayón',
  'golpe',
  'abolladura',
  'piedra',
  'otro',
] as const;

export type ZonaDano = (typeof ZONAS_DANO)[number];
export type TipoDano = (typeof TIPOS_DANO)[number];

export interface DanoVehiculo {
  id: number;
  orden_id: number;
  zona: string;
  tipo: string;
  descripcion: string | null;
  es_previo: boolean;
  foto_id: number | null;
  registrado_por: number | null;
  created_at: string;
  updated_at: string;
  activo: boolean;
  foto_url?: string | null;
}

export interface DanoVehiculoPayload {
  zona: ZonaDano;
  tipo: TipoDano;
  descripcion?: string | null;
  es_previo: boolean;
  foto_id?: number | null;
}

export interface DanoVehiculoUpdatePayload {
  zona?: ZonaDano;
  tipo?: TipoDano;
  descripcion?: string | null;
  es_previo?: boolean;
  foto_id?: number | null;
  activo?: boolean;
}