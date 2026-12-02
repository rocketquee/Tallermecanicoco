/** Tipos para notas internas de la orden (Bloque 4 - Mecánico). */

export type VisibilidadNota = 'Taller' | 'Administracion';

export const VISIBILIDADES_NOTA: ReadonlyArray<{
  valor: VisibilidadNota;
  etiqueta: string;
  descripcion: string;
}> = [
  { valor: 'Taller', etiqueta: 'Taller', descripcion: 'Visible para mecánico y recepción' },
  { valor: 'Administracion', etiqueta: 'Administración', descripcion: 'Solo visible para administrador' },
];

export interface NotaOrden {
  id: number;
  orden_id: number;
  usuario_id: number;
  visibilidad: VisibilidadNota;
  texto: string;
  created_at: string;
  updated_at: string;
  activo: boolean;
  usuario_nombre?: string | null;
}

export interface NotaOrdenPayload {
  visibilidad: VisibilidadNota;
  texto: string;
}