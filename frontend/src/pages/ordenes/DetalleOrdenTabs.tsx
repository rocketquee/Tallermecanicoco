/** Componentes de paneles para las tabs del detalle de orden (Bloque 4). */

import { Boton } from '../../components/ui/Boton'
import { Gauge } from 'lucide-react'
import { formatearFechaCorta } from '../../lib/formato'
import { getEstadoPuntoInfo } from '../../types/inspecciones'
import { ZONAS_DANO, TIPOS_DANO } from '../../types/danos'
import { VISIBILIDADES_NOTA } from '../../types/notas'
import type { Inspeccion, PlantillaPunto } from '../../types/inspecciones'
import type { DanoVehiculo } from '../../types/danos'
import type { TiempoTrabajo, TiempoAbierto } from '../../types/tiempos'
import type { NotaOrden } from '../../types/notas'
import type { UsuarioSesion as Usuario } from '../../types/auth'

import { SubirFotos } from '../../components/fotos/SubirFotos'
import { GaleriaFotos } from '../../components/fotos/ GaleriaFotos'

// -----------------------------------------------------------------------------
// Inspección
// -----------------------------------------------------------------------------
interface InspeccionPanelProps {
  inspeccion: Inspeccion
  plantilla: PlantillaPunto[]
  usuario: Usuario
}

export function InspeccionPanel({
  inspeccion,
  plantilla,
  usuario,
}: InspeccionPanelProps) {
  const esRecepcion = inspeccion.tipo === 'Recepcion'
  const puedeEditar =
    (usuario.rol === 'Administrador') ||
    (usuario.rol === 'Recepcion' && esRecepcion) ||
    (usuario.rol === 'Mecanico' && !esRecepcion)

  const puntosPorCategoria = new Map<string, (typeof inspeccion.puntos)[0][]>()
  for (const punto of inspeccion.puntos) {
    const arr = puntosPorCategoria.get(punto.categoria) ?? []
    arr.push(punto)
    puntosPorCategoria.set(punto.categoria, arr)
  }

  const categorias = plantilla.length > 0
    ? [...new Set(plantilla.map((p) => p.categoria))].sort()
    : Array.from(puntosPorCategoria.keys()).sort()

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h4 className="text-[12px] font-semibold tracking-wide uppercase text-sky-400">
          {inspeccion.tipo === 'Recepcion' ? '📋 Inspección de Recepción' : '🔧 Inspección Multipunto'}
        </h4>
        <div className="flex items-center gap-2 text-[11px] text-faint">
          {esRecepcion && (
            <>
              {inspeccion.kilometraje !== null && (
                <span className="px-2 py-0.5 rounded bg-white/[0.03] border border-line">
                  KM: {inspeccion.kilometraje.toLocaleString('es-MX')}
                </span>
              )}
              {inspeccion.nivel_combustible !== null && (
                <span className="px-2 py-0.5 rounded bg-white/[0.03] border border-line">
                  Combustible: {inspeccion.nivel_combustible}%
                </span>
              )}
              {inspeccion.firma_cliente && (
                <span className="px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-500/30 text-emerald-400">
                  ✓ Firmado por cliente
                </span>
              )}
            </>
          )}
        </div>
      </div>

      {esRecepcion && (
        <div className="grid gap-3 sm:grid-cols-2 text-[11px] text-muted">
          {inspeccion.testigos_tablero && (
            <div className="col-span-2">
              <p className="font-medium">Testigos del tablero:</p>
              <p>{inspeccion.testigos_tablero}</p>
            </div>
          )}
          {inspeccion.objetos_personales && (
            <div className="col-span-2">
              <p className="font-medium">Objetos personales:</p>
              <p>{inspeccion.objetos_personales}</p>
            </div>
          )}
          {inspeccion.observaciones && (
            <div className="col-span-2">
              <p className="font-medium">Observaciones:</p>
              <p>{inspeccion.observaciones}</p>
            </div>
          )}
        </div>
      )}

      <div className="space-y-3">
        {categorias.map((categoria) => (
          <div key={categoria} className="rounded-panel border border-line bg-white/[0.02] p-3">
            <h5 className="text-[10px] font-semibold tracking-wide uppercase text-faint mb-2">
              {categoria}
            </h5>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {plantilla.length > 0
                ? plantilla
                    .filter((p) => p.categoria === categoria)
                    .sort((a, b) => a.orden_visual - b.orden_visual)
                    .map((p) => {
                      const puntoGuardado = inspeccion.puntos.find(
                        (pg) => pg.categoria === categoria && pg.punto === p.punto
                      )
                      const estado = puntoGuardado?.estado ?? 'Bueno'
                      const esNoAplica = estado === 'No_aplica'
                      return (
                        <div
                          key={p.punto}
                          className="flex items-center gap-2 p-2 rounded bg-white/[0.02] border border-line/50"
                        >
                          <span className="flex-1 text-[11px] text-foreground truncate">{p.punto}</span>
                          <div className="flex items-center gap-1">
                            <Boton size="lg" variante="exito" className="h-12 w-12">
                              <span className="text-[10px]">Bueno</span>
                            </Boton>
                            <Boton size="lg" variante="advertencia" className="h-12 w-12">
                              <span className="text-[10px]">Atención</span>
                            </Boton>
                            <Boton size="lg" variante="peligro" className="h-12 w-12">
                              <span className="text-[10px]">Urgente</span>
                            </Boton>
                          </div>
                          {esNoAplica ? (
                            <Boton size="sm" variante="secundario" className="h-8 w-8 flex items-center justify-center">
                              <span className="text-[10px] font-medium">No aplica</span>
                            </Boton>
                          ) : (
                            <span
                              className="inline-flex items-center px-2 py-0.5 rounded text-[8px] font-semibold bg-white/[0.8] border border-line"
                            >
                              {estado}
                            </span>
                          )}
                          {puntoGuardado?.nota && (
                            <span className="text-[9px] text-faint italic">{puntoGuardado.nota}</span>
                          )}
                        </div>
                      )
                    })
                : Array.from(puntosPorCategoria.get(categoria) ?? []).map((punto) => {
                    const esNoAplica = punto.estado === 'No_aplica'
                    return (
                      <div
                        key={punto.punto}
                        className="flex items-center gap-2 p-2 rounded bg-white/[0.02] border border-line/50"
                      >
                        <span className="flex-1 text-[11px] text-foreground truncate">{punto.punto}</span>
                        <div className="flex items-center gap-1">
                          <Boton size="lg" variante="exito" className="h-12 w-12">
                            <span className="text-[10px]">Bueno</span>
                          </Boton>
                          <Boton size="lg" variante="advertencia" className="h-12 w-12">
                            <span className="text-[10px]">Atención</span>
                          </Boton>
                          <Boton size="lg" variante="peligro" className="h-12 w-12">
                            <span className="text-[10px]">Urgente</span>
                          </Boton>
                        </div>
                        {esNoAplica ? (
                          <Boton size="sm" variante="secundario" className="h-8 w-8">
                            <span className="text-[8px]">No aplica</span>
                          </Boton>
                        ) : (
                          <span
                            className="inline-flex items-center px-2 py-0.5 rounded text-[8px] font-semibold bg-white/[0.8] border border-line"
                          >
                            {punto.estado}
                          </span>
                        )}
                        {punto.nota && (
                          <span className="text-[9px] text-faint italic">{punto.nota}</span>
                        )}
                      </div>
                    )
                  })}
            </div>
          </div>
        ))}
      </div>

      {puedeEditar && (
        <p className="text-[10px] text-sky-400 italic">
          Use "Registrar Avance" para editar esta inspección.
        </p>
      )}
    </div>
  )
}

// -----------------------------------------------------------------------------
// Daños
// -----------------------------------------------------------------------------
interface DanoPanelProps {
  dano: DanoVehiculo
}

export function DanoPanel({ dano }: DanoPanelProps) {
  const zonaLabel = ZONAS_DANO.includes(dano.zona) ? dano.zona : `📍 ${dano.zona}`
  const tipoLabel = TIPOS_DANO.includes(dano.tipo) ? dano.tipo : `🔧 ${dano.tipo}`

  return (
    <div className="flex items-start gap-3 p-3 rounded-panel border border-line bg-white/[0.02]">
      <div className="flex-shrink-0 w-10 h-10 rounded-full border border-line bg-white/[0.03] flex items-center justify-center">
        {dano.es_previo ? (
          <span className="text-[10px] font-bold text-amber-400">⚠</span>
        ) : (
          <span className="text-[10px] font-bold text-red-400">🔧</span>
        )}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 rounded text-[9px] font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30">
            {dano.es_previo ? 'Previo' : 'En taller'}
          </span>
          <span className="px-2 py-0.5 rounded text-[9px] font-semibold bg-sky-500/20 text-sky-400 border border-sky-500/30">
            {zonaLabel}
          </span>
          <span className="px-2 py-0.5 rounded text-[9px] font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
            {tipoLabel}
          </span>
        </div>
        {dano.descripcion && (
          <p className="mt-1 text-[11px] text-muted">{dano.descripcion}</p>
        )}
        <p className="mt-1 text-[10px] text-faint">
          {formatearFechaCorta(dano.created_at.slice(0, 10))} · Registrado por: {dano.registrado_por ?? '—'}
        </p>
      </div>
      {dano.foto_url && (
        <a
          href={dano.foto_url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex-shrink-0 p-2 rounded hover:bg-white/[0.04] transition"
          title="Ver foto"
        >
          <span className="text-[12px]">📷</span>
        </a>
      )}
    </div>
  )
}

// -----------------------------------------------------------------------------
// Notas
// -----------------------------------------------------------------------------
interface NotaPanelProps {
  nota: NotaOrden
}

export function NotaPanel({ nota }: NotaPanelProps) {
  const visibilidadInfo = VISIBILIDADES_NOTA.find((v) => v.valor === nota.visibilidad)
  const color = nota.visibilidad === 'Administracion' ? 'text-violet-400 border-violet-500/30 bg-violet-500/20' : 'text-sky-400 border-sky-500/30 bg-sky-500/20'

  return (
    <div className="p-3 rounded-panel border border-line bg-white/[0.02]">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`px-2 py-0.5 rounded text-[9px] font-semibold ${color}`}>
              {visibilidadInfo?.etiqueta ?? nota.visibilidad}
            </span>
            <span className="text-[10px] text-faint">
              {nota.usuario_nombre ?? `Usuario #${nota.usuario_id}`}
            </span>
            <span className="text-[10px] text-faint">
              {formatearFechaCorta(nota.created_at.slice(0, 10))}
            </span>
          </div>
          <p className="text-[11px] text-foreground whitespace-pre-wrap">{nota.texto}</p>
        </div>
      </div>
    </div>
  )
}

// -----------------------------------------------------------------------------
// Tiempo
// -----------------------------------------------------------------------------
interface TiempoAbiertoPanelProps {
  tiempo: TiempoAbierto
  onDetener: () => void
}

export function TiempoAbiertoPanel({ tiempo, onDetener }: TiempoAbiertoPanelProps) {
  const horas = Math.floor(tiempo.segundos_transcurridos / 3600)
  const minutos = Math.floor((tiempo.segundos_transcurridos % 3600) / 60)
  const segundos = tiempo.segundos_transcurridos % 60

  return (
    <div className="mb-4 p-4 rounded-panel border-2 border-sky-500/50 bg-sky-500/10">
      <div className="flex items-center justify-between gap-3 mb-2">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 rounded text-[9px] font-semibold bg-sky-500/20 text-sky-400 border border-sky-500/30 animate-pulse">
            ⏱ EN CURSO
          </span>
          <span className="text-[11px] font-medium text-sky-400">{tiempo.tarea}</span>
        </div>
        <Boton onClick={onDetener} variante="secundario" className="min-h-10">
          Detener
        </Boton>
      </div>
      <div className="flex items-center gap-4 text-[11px] font-mono tabular-nums">
        <span>⏱ {String(horas).padStart(2, '0')}:{String(minutos).padStart(2, '0')}:{String(segundos).padStart(2, '0')}</span>
        <span className="text-faint">desde {formatearFechaCorta(tiempo.inicio.slice(0, 10))} {new Date(tiempo.inicio).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' })}</span>
      </div>
    </div>
  )
}

interface TiemposListadoProps {
  tiempos: TiempoTrabajo[]
}

export function TiemposListado({ tiempos }: TiemposListadoProps) {
  if (tiempos.length === 0) {
    return (
      <div className="text-center py-8 text-faint">
        <Gauge className="h-10 w-10 mx-auto mb-2 text-muted" />
        <p>No hay registros de tiempo.</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      <h5 className="text-[10px] font-semibold tracking-wide uppercase text-faint">Historial</h5>
      {tiempos.map((t) => {
        const duracion = t.duracion_segundos
        const horas = duracion ? Math.floor(duracion / 3600) : 0
        const minutos = duracion ? Math.floor((duracion % 3600) / 60) : 0

        return (
          <div key={t.id} className="p-3 rounded-panel border border-line bg-white/[0.02]">
            <div className="flex items-center justify-between gap-3">
              <div className="flex-1 min-w-0">
                <p className="text-[11px] font-medium text-foreground">{t.tarea}</p>
                <p className="text-[10px] text-faint">
                  {formatearFechaCorta(t.inicio.slice(0, 10))} · {new Date(t.inicio).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' })}
                  {t.fin && ` – ${new Date(t.fin).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' })}`}
                </p>
              </div>
              {duracion !== null && (
                <span className="text-[11px] font-mono tabular-nums text-sky-400">
                  {String(horas).padStart(2, '0')}:{String(minutos).padStart(2, '0')}
                </span>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}