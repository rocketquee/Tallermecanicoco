/** Tipos para inspecciones (Bloque 4 - Mecánico). */

export type EstadoPuntoInspeccion = 'Bueno' | 'Atencion' | 'Urgente' | 'No_aplica';
export type TipoInspeccion = 'Recepcion' | 'Multipunto';

export const ESTADOS_PUNTO_INSPECCION: ReadonlyArray<{
  valor: EstadoPuntoInspeccion;
  etiqueta: string;
  color: string; // Para botones tipo semáforo
}> = [
  { valor: 'Bueno', etiqueta: 'Bueno', color: 'bg-emerald-500' },
  { valor: 'Atencion', etiqueta: 'Atención', color: 'bg-amber-500' },
  { valor: 'Urgente', etiqueta: 'Urgente', color: 'bg-red-500' },
  { valor: 'No_aplica', etiqueta: 'No aplica', color: 'bg-slate-400' },
];

export function getEstadoPuntoInfo(estado: EstadoPuntoInspeccion) {
  return ESTADOS_PUNTO_INSPECCION.find((e) => e.valor === estado) ?? ESTADOS_PUNTO_INSPECCION[0];
}

export interface InspeccionPunto {
  id: number;
  inspeccion_id: number;
  categoria: string;
  punto: string;
  estado: EstadoPuntoInspeccion;
  nota: string | null;
  created_at: string;
  updated_at: string;
  activo: boolean;
}

export interface Inspeccion {
  id: number;
  orden_id: number;
  tipo: TipoInspeccion;
  kilometraje: number | null;
  nivel_combustible: number | null;
  testigos_tablero: string | null;
  objetos_personales: string | null;
  observaciones: string | null;
  firma_cliente: boolean;
  realizada_por: number | null;
  created_at: string;
  updated_at: string;
  activo: boolean;
  puntos: InspeccionPunto[];
}

export interface PlantillaPunto {
  id: number;
  tipo: TipoInspeccion;
  categoria: string;
  punto: string;
  orden_visual: number;
  activo: boolean;
}

export interface RecomendacionUrgente {
  inspeccion_id: number;
  categoria: string;
  punto: string;
  nota: string | null;
  orden_id: number;
}

/** Payload para crear/actualizar un punto */
export interface InspeccionPuntoPayload {
  categoria: string;
  punto: string;
  estado: EstadoPuntoInspeccion;
  nota?: string | null;
}

/** Payload para inspección de recepción */
export interface InspeccionRecepcionPayload {
  kilometraje?: number | null;
  nivel_combustible?: number | null;
  testigos_tablero?: string | null;
  objetos_personales?: string | null;
  observaciones?: string | null;
  firma_cliente?: boolean;
  puntos: InspeccionPuntoPayload[];
}

/** Payload para inspección multipunto */
export interface InspeccionMultipuntoPayload {
  puntos: InspeccionPuntoPayload[];
}