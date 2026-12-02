/** Tipos para cronómetro de trabajo (Bloque 4 - Mecánico). */

export interface TiempoTrabajo {
  id: number;
  orden_id: number;
  mecanico_id: number;
  tarea: string;
  inicio: string;
  fin: string | null;
  created_at: string;
  updated_at: string;
  activo: boolean;
  duracion_segundos: number | null;
}

export interface TiempoAbierto {
  id: number;
  orden_id: number;
  tarea: string;
  inicio: string;
  segundos_transcurridos: number;
}

export interface TiempoTrabajoIniciarPayload {
  orden_id: number;
  tarea: string;
}
