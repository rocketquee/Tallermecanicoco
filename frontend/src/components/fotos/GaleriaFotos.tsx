/** Componente GaleriaFotos (Bloque 5 - Fotos).

Galería por orden con:
- Filtro por etapa (Ingreso/Proceso/Entrega)
- Vista ampliada (lightbox) con navegación
- Información de metadatos (fecha, usuario, tamaño, SHA-256)
- Solo Admin ve opción de baja lógica
*/

import { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  Filter,
  Hash,
  Loader2,
  Trash2,
  X,
} from 'lucide-react'
import { Boton } from '../ui/Boton'
import { CampoSelect } from '../formularios/CampoSelect'
import { Panel, PanelCabecera } from '../ui/Panel'
import { ETAPAS_FOTO, getEtapaFotoInfo, type EtapaFoto, type FotoVehiculo } from '../../types/fotos'
import { listarFotos, eliminarFoto } from '../../services/fotos'
import { mensajeDeError } from '../../services/errores'
import { useAuth } from '../../context/useAuth'
import { formatearFechaCorta, formatearTamano } from '../../lib/formato'

interface Props {
  ordenId: number
  onFotosActualizadas?: () => void
  compacta?: boolean
}

export function GaleriaFotos({ ordenId, onFotosActualizadas, compacta = false }: Props) {
  const { usuario } = useAuth()
  const [fotos, setFotos] = useState<FotoVehiculo[]>([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filtroEtapa, setFiltroEtapa] = useState<EtapaFoto | 'todas'>('todas')

  // Lightbox
  const [indiceLightbox, setIndiceLightbox] = useState<number | null>(null)
  const [cargandoLightbox, setCargandoLightbox] = useState(false)

  // Confirmar baja
  const [confirmarBaja, setConfirmarBaja] = useState<{ fotoId: number; motivo: string } | null>(null)

  const cargar = useCallback(async () => {
    setCargando(true)
    setError(null)
    try {
      const etapa = filtroEtapa === 'todas' ? undefined : filtroEtapa
      const data = await listarFotos(ordenId, etapa)
      setFotos(data)
    } catch (err) {
      setError(mensajeDeError(err, 'No se pudieron cargar las fotos'))
    } finally {
      setCargando(false)
    }
  }, [ordenId, filtroEtapa])

  useEffect(() => {
    cargar()
  }, [cargar])

  const fotosFiltradas = fotos

  const abrirLightbox = (index: number) => {
    setIndiceLightbox(index)
  }

  const cerrarLightbox = () => {
    setIndiceLightbox(null)
  }

  const navegar = (delta: number) => {
    if (indiceLightbox === null) return
    const nuevo = (indiceLightbox + delta + fotosFiltradas.length) % fotosFiltradas.length
    setIndiceLightbox(nuevo)
  }

  const handleEliminar = async (fotoId: number, motivo: string) => {
    try {
      await eliminarFoto(ordenId, fotoId, motivo)
      setConfirmarBaja(null)
      await cargar()
      onFotosActualizadas?.()
    } catch (err) {
      setError(mensajeDeError(err, 'No se pudo eliminar la foto'))
    }
  }

  const fotoActual = indiceLightbox !== null ? fotosFiltradas[indiceLightbox] : null

  if (compacta && fotos.length === 0) {
    return null
  }

  return (
    <div className="space-y-4">
      {!compacta && (
        <Panel>
          <PanelCabecera
            titulo="Galería de fotos"
            descripcion={`Fotos del vehículo en esta orden (${fotos.length} total)`}
            extra={
              <div className="flex items-center gap-2">
                <CampoSelect
                  id="galeria-filtro-etapa"
                  etiqueta="Filtrar"
                  value={filtroEtapa}
                  onChange={(e) => setFiltroEtapa(e.target.value as EtapaFoto | 'todas')}
                  className="w-40"
                >
                  <option value="todas">
                    <Filter className="h-3.5 w-3.5" /> Todas
                  </option>
                  {ETAPAS_FOTO.map((e) => (
                    <option key={e.valor} value={e.valor}>
                      {e.icono} {e.etiqueta}
                    </option>
                  ))}
                </CampoSelect>
                <Boton
                  variante="secundario"
                  onClick={cargar}
                  disabled={cargando}
                >
                  {cargando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : 'Actualizar'}
                </Boton>
              </div>
            }
          />
          {error && (
            <div className="mb-4 flex items-center gap-2 rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
              <Boton variante="secundario" onClick={cargar}>
                Reintentar
              </Boton>
            </div>
          )}

          {cargando ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted" />
            </div>
          ) : fotosFiltradas.length === 0 ? (
            <div className="text-center py-12 text-faint">
              <Hash className="h-12 w-12 mx-auto mb-3 text-muted" />
              <p>No hay fotos{filtroEtapa !== 'todas' ? ` en etapa ${filtroEtapa}` : ''}.</p>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {fotosFiltradas.map((foto, index) => (
                <FotoTarjeta
                  key={foto.id}
                  foto={foto}
                  index={index}
                  onClick={() => abrirLightbox(index)}
                  onEliminar={usuario?.rol === 'Administrador' ? handleEliminar : undefined}
                />
              ))}
            </div>
          )}
        </Panel>
      )}

      {compacta && fotos.length > 0 && (
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {fotosFiltradas.slice(0, 8).map((foto, index) => (
            <FotoTarjeta
              key={foto.id}
              foto={foto}
              index={index}
              onClick={() => abrirLightbox(index)}
              compacta
            />
          ))}
          {fotos.length > 8 && (
            <div
              className="relative aspect-square rounded-panel border border-line bg-white/[0.02] flex items-center justify-center"
              onClick={() => abrirLightbox(8)}
            >
              <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                <span className="text-white text-2xl font-bold">+{fotos.length - 8}</span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Lightbox */}
      {indiceLightbox !== null && fotoActual && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/95"
          onClick={cerrarLightbox}
          role="dialog"
          aria-modal="true"
          aria-label="Vista ampliada"
        >
          <button
            onClick={(e) => { e.stopPropagation(); navegar(-1); }}
            className="absolute left-4 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/10 text-white hover:bg-white/20 transition"
            aria-label="Anterior"
          >
            <ChevronLeft className="h-8 w-8" />
          </button>

          <div className="relative max-w-[90vw] max-h-[90vh]" onClick={(e) => e.stopPropagation()}>
            {cargandoLightbox ? (
              <div className="flex items-center justify-center w-[60vw] h-[60vh] bg-white/[0.02]">
                <Loader2 className="h-10 w-10 animate-spin text-white" />
              </div>
            ) : (
              <img
                src={fotoActual.url_foto}
                alt={`Foto ${indiceLightbox + 1} de ${fotosFiltradas.length}`}
                className="max-w-[90vw] max-h-[80vh] object-contain"
                onLoad={() => setCargandoLightbox(false)}
              />
            )}
            <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/80 to-transparent text-white">
              <p className="text-[12px] font-medium">
                {getEtapaFotoInfo(fotoActual.etapa).icono} {getEtapaFotoInfo(fotoActual.etapa).etiqueta}
                {fotoActual.firma_conformidad && ' · ✓ Conformidad'}
              </p>
              <p className="text-[11px] opacity-80">
                {formatearFechaCorta(fotoActual.created_at.slice(0, 10))} ·{' '}
                {formatearTamano(fotoActual.tamano_bytes ?? 0)} · {fotoActual.mime_type}
              </p>
            </div>
          </div>

          <button
            onClick={(e) => { e.stopPropagation(); navegar(1); }}
            className="absolute right-4 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/10 text-white hover:bg-white/20 transition"
            aria-label="Siguiente"
          >
            <ChevronRight className="h-8 w-8" />
          </button>

          <button
            onClick={cerrarLightbox}
            className="absolute top-4 right-4 p-2 rounded-full bg-white/10 text-white hover:bg-white/20 transition"
            aria-label="Cerrar"
          >
            <X className="h-6 w-6" />
          </button>

          {/* Panel de info lateral */}
          <div className="absolute right-0 top-0 bottom-0 w-80 bg-white/[0.03] border-l border-line p-4 overflow-y-auto text-white">
            <h4 className="font-medium mb-4">Metadatos</h4>
            <dl className="space-y-3 text-[12px]">
              <div>
                <dt className="opacity-50">ID</dt>
                <dd className="font-mono">{fotoActual.id}</dd>
              </div>
              <div>
                <dt className="opacity-50">Etapa</dt>
                <dd>{getEtapaFotoInfo(fotoActual.etapa).etiqueta}</dd>
              </div>
              <div>
                <dt className="opacity-50">Origen</dt>
                <dd>{fotoActual.origen}</dd>
              </div>
              <div>
                <dt className="opacity-50">Fecha</dt>
                <dd>{formatearFechaCorta(fotoActual.created_at.slice(0, 10))} {new Date(fotoActual.created_at).toLocaleTimeString()}</dd>
              </div>
              <div>
                <dt className="opacity-50">Tamaño</dt>
                <dd>{formatearTamano(fotoActual.tamano_bytes ?? 0)}</dd>
              </div>
              <div>
                <dt className="opacity-50">Tipo</dt>
                <dd>{fotoActual.mime_type}</dd>
              </div>
              {fotoActual.sha256 && (
                <div>
                  <dt className="opacity-50">SHA-256</dt>
                  <dd className="font-mono text-[10px] break-all">{fotoActual.sha256}</dd>
                </div>
              )}
              {fotoActual.zona && (
                <div>
                  <dt className="opacity-50">Zona</dt>
                  <dd>{fotoActual.zona}</dd>
                </div>
              )}
              {fotoActual.descripcion && (
                <div>
                  <dt className="opacity-50">Descripción</dt>
                  <dd>{fotoActual.descripcion}</dd>
                </div>
              )}
              <div>
                <dt className="opacity-50">Subido por</dt>
                <dd>Usuario #{fotoActual.subida_por ?? '—'}</dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {/* Modal confirmar baja */}
      {confirmarBaja && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70" onClick={() => setConfirmarBaja(null)}>
          <div className="w-full max-w-md rounded-panel border border-line bg-panel p-5" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-[15px] font-semibold mb-4">Confirmar baja de foto</h3>
            <p className="text-[12px] text-muted mb-4">
              Esta acción marcará la foto como inactiva. No se eliminará el archivo del almacenamiento.
            </p>
            <label className="block mb-4">
              <span className="block text-[11px] font-medium mb-1">Motivo (obligatorio)</span>
              <textarea
                value={confirmarBaja.motivo}
                onChange={(e) => setConfirmarBaja({ ...confirmarBaja, motivo: e.target.value })}
                rows={3}
                className="w-full rounded-panel border border-line bg-white/[0.02] p-3 text-[12px] focus:border-sky-500 focus:outline-none"
                placeholder="Escribe el motivo…"
              />
            </label>
            <div className="flex justify-end gap-2">
              <Boton variante="secundario" onClick={() => setConfirmarBaja(null)}>
                Cancelar
              </Boton>
              <Boton
                onClick={() => handleEliminar(confirmarBaja.fotoId, confirmarBaja.motivo)}
                disabled={!confirmarBaja.motivo.trim()}
              >
                Confirmar baja
              </Boton>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function FotoTarjeta({
  foto,
  index,
  onClick,
  onEliminar,
  compacta = false,
}: {
  foto: FotoVehiculo
  index: number
  onClick: () => void
  onEliminar?: (fotoId: number, motivo: string) => void
  compacta?: boolean
}) {
  const info = getEtapaFotoInfo(foto.etapa)

  return (
    <div
      className="relative group rounded-panel border border-line bg-white/[0.02] overflow-hidden cursor-pointer"
      onClick={onClick}
    >
      <div className="aspect-square relative">
        <img
          src={foto.url_foto}
          alt={`Foto ${index + 1}`}
          className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
          loading="lazy"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
        <span className="absolute top-2 left-2 px-2 py-0.5 rounded text-[9px] font-semibold bg-white/90">
          {info.icono} {info.etiqueta}
        </span>
        {foto.firma_conformidad && (
          <span className="absolute top-2 right-2 px-2 py-0.5 rounded text-[9px] font-semibold bg-emerald-500/90 text-white">
            ✓ Conformidad
          </span>
        )}
        <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between opacity-0 group-hover:opacity-100 transition-opacity">
          <span className="px-2 py-1 rounded bg-white/90 text-[10px]">
            {formatearTamano(foto.tamano_bytes ?? 0)}
          </span>
          {!compacta && onEliminar && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation()
                const motivo = prompt('Motivo de la baja (obligatorio):')
                if (motivo?.trim()) onEliminar(foto.id, motivo.trim())
              }}
              className="p-2 rounded bg-negative/90 text-white hover:bg-negative transition"
              aria-label="Dar de baja"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
      {!compacta && (
        <div className="p-2 border-t border-line">
          <p className="text-[11px] font-medium truncate">{foto.descripcion ?? 'Sin descripción'}</p>
          <p className="text-[10px] text-faint truncate">
            {formatearFechaCorta(foto.created_at.slice(0, 10))} · {foto.mime_type}
          </p>
        </div>
      )}
    </div>
  )
}