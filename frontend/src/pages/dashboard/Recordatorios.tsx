/** Recordatorios de mantenimiento + Encuestas (Bloque 6 - Panel Premium Admin). */

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowLeft,
  Bell,
  CheckCircle,
  Loader2,
  Plus,
  RefreshCw,
  Star,
  X,
} from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { Panel } from '../../components/ui/Panel'
import { listarRecordatorios, crearRecordatorio, cumplirRecordatorio, listarEncuestas, crearEncuesta } from '../../services/dashboard'
import type { Recordatorio, RecordatorioCreate, Encuesta, EncuestaCreate } from '../../types/dashboard'
import { mensajeDeError } from '../../services/errores'
import { formatearFechaCorta } from '../../lib/formato'

export function Recordatorios() {
  const [tab, setTab] = useState<'recordatorios' | 'encuestas'>('recordatorios')
  const [recordatorios, setRecordatorios] = useState<Recordatorio[]>([])
  const [encuestas, setEncuestas] = useState<Encuesta[]>([])
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Modales
  const [mostrarNuevoRecordatorio, setMostrarNuevoRecordatorio] = useState(false)
  const [mostrarNuevaEncuesta, setMostrarNuevaEncuesta] = useState(false)

  // Form recordatorio
  const [nuevoRecordatorio, setNuevoRecordatorio] = useState<RecordatorioCreate>({
    vehiculo_id: 0,
    servicio_id: undefined,
    descripcion: '',
    fecha_objetivo: undefined,
    km_objetivo: undefined,
  })

  // Form encuesta
  const [nuevaEncuesta, setNuevaEncuesta] = useState<EncuestaCreate>({
    orden_id: 0,
    calificacion: 5,
    comentario: '',
  })

  const cargar = async () => {
    setCargando(true)
    setError(null)
    try {
      const [recs, enqs] = await Promise.all([
        listarRecordatorios(30),
        listarEncuestas(),
      ])
      setRecordatorios(recs)
      setEncuestas(enqs)
    } catch (err) {
      setError(mensajeDeError(err, 'No se pudieron cargar los datos'))
    } finally {
      setCargando(false)
    }
  }

  useEffect(() => {
    cargar()
  }, [])

  const handleCrearRecordatorio = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!nuevoRecordatorio.vehiculo_id || !nuevoRecordatorio.descripcion.trim()) {
      setError('Complete vehículo y descripción')
      return
    }
    if (!nuevoRecordatorio.fecha_objetivo && !nuevoRecordatorio.km_objetivo) {
      setError('Debe indicar al menos fecha objetivo o km objetivo')
      return
    }
    try {
      await crearRecordatorio({
        ...nuevoRecordatorio,
        descripcion: nuevoRecordatorio.descripcion.trim(),
      })
      setMostrarNuevoRecordatorio(false)
      setNuevoRecordatorio({ vehiculo_id: 0, descripcion: '', fecha_objetivo: undefined, km_objetivo: undefined })
      await cargar()
    } catch (err) {
      setError(mensajeDeError(err, 'Error al crear recordatorio'))
    }
  }

  const handleCumplir = async (recordatorioId: number) => {
    try {
      await cumplirRecordatorio(recordatorioId)
      await cargar()
    } catch (err) {
      setError(mensajeDeError(err, 'Error al marcar como cumplido'))
    }
  }

  const handleCrearEncuesta = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!nuevaEncuesta.orden_id || !nuevaEncuesta.calificacion) {
      setError('Complete orden y calificación')
      return
    }
    try {
      await crearEncuesta({
        ...nuevaEncuesta,
        comentario: nuevaEncuesta.comentario?.trim() || undefined,
      })
      setMostrarNuevaEncuesta(false)
      setNuevaEncuesta({ orden_id: 0, calificacion: 5, comentario: '' })
      await cargar()
    } catch (err) {
      setError(mensajeDeError(err, 'Error al crear encuesta'))
    }
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Recordatorios y Encuestas"
        titulo="Recordatorios y Encuestas"
        descripcion="Mantenimiento programado y satisfacción del cliente"
        acciones={
          <>
            <Link to="/dashboard" className={clasesBoton('secundario')}>
              <ArrowLeft className="h-3.5 w-3.5" />
              Dashboard
            </Link>
            <Boton
              variante="secundario"
              onClick={cargar}
              disabled={cargando}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${cargando ? 'animate-spin' : ''}`} />
              Actualizar
            </Boton>
          </>
        }
      />

      {error && (
        <div className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">
          {error}
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-line">
        <nav className="flex gap-1" role="tablist">
          {[
            { id: 'recordatorios', label: 'Recordatorios', icon: <Bell className="h-4 w-4" /> },
            { id: 'encuestas', label: 'Encuestas', icon: <Star className="h-4 w-4" /> },
          ].map((t) => (
            <button
              key={t.id}
              role="tab"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id as 'recordatorios' | 'encuestas')}
              className={`flex items-center gap-1.5 px-3 py-2.5 text-[11px] font-medium transition rounded-t-panel border-b-2 -mb-px whitespace-nowrap ${
                tab === t.id
                  ? 'border-sky-500 text-sky-400 bg-sky-500/10'
                  : 'text-faint hover:text-foreground hover:bg-white/[0.02] border-transparent'
              }`}
            >
              <span className="flex h-5 w-5 items-center justify-center">{t.icon}</span>
              {t.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab: Recordatorios */}
      {tab === 'recordatorios' && (
        <div className="space-y-5">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-[13px] font-semibold">Recordatorios próximos 30 días ({recordatorios.length})</h3>
            <Boton onClick={() => setMostrarNuevoRecordatorio(true)}>
              <Plus className="h-4 w-4" /> Nuevo recordatorio
            </Boton>
          </div>

          {cargando ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted" />
            </div>
          ) : recordatorios.length === 0 ? (
            <Panel className="text-center py-12">
              <Bell className="h-12 w-12 mx-auto mb-3 text-muted" />
              <p className="text-faint">No hay recordatorios próximos</p>
              <Boton onClick={() => setMostrarNuevoRecordatorio(true)} className="mt-4">
                <Plus className="h-3.5 w-3.5" /> Crear el primero
              </Boton>
            </Panel>
          ) : (
            <div className="space-y-3">
              {recordatorios.map((r) => (
                <RecordatorioCard
                  key={r.id}
                  recordatorio={r}
                  onCumplir={() => handleCumplir(r.id)}
                />
              ))}
            </div>
          )}

          {/* Modal: Nuevo recordatorio */}
          {mostrarNuevoRecordatorio && (
            <Modal onClose={() => setMostrarNuevoRecordatorio(false)} titulo="Nuevo recordatorio de mantenimiento">
              <form onSubmit={handleCrearRecordatorio} className="space-y-4">
                <CampoTexto
                  id="rec-vehiculo"
                  etiqueta="Vehículo ID *"
                  type="number"
                  min={1}
                  value={String(nuevoRecordatorio.vehiculo_id)}
                  onChange={e => setNuevoRecordatorio({ ...nuevoRecordatorio, vehiculo_id: Number(e.target.value) })}
                  required
                  placeholder="ID del vehículo (buscar en /vehiculos)"
                />
                <CampoTexto
                  id="rec-servicio"
                  etiqueta="Servicio ID (opcional)"
                  type="number"
                  min={1}
                  value={String(nuevoRecordatorio.servicio_id || '')}
                  onChange={e => setNuevoRecordatorio({ ...nuevoRecordatorio, servicio_id: e.target.value ? Number(e.target.value) : undefined })}
                />
                <CampoAreaTexto
                  id="rec-descripcion"
                  etiqueta="Descripción *"
                  value={nuevoRecordatorio.descripcion}
                  onChange={e => setNuevoRecordatorio({ ...nuevoRecordatorio, descripcion: e.target.value })}
                  rows={3}
                  required
                  placeholder="Ej. Cambio de aceite, revisión frenos, alineación..."
                />
                <div className="grid gap-4 sm:grid-cols-2">
                  <CampoTexto
                    id="rec-fecha"
                    etiqueta="Fecha objetivo"
                    type="date"
                    value={nuevoRecordatorio.fecha_objetivo || ''}
                    onChange={e => setNuevoRecordatorio({ ...nuevoRecordatorio, fecha_objetivo: e.target.value || undefined })}
                    min={new Date().toISOString().split('T')[0]}
                  />
                  <CampoTexto
                    id="rec-km"
                    etiqueta="Km objetivo"
                    type="number"
                    min={0}
                    value={String(nuevoRecordatorio.km_objetivo || '')}
                    onChange={e => setNuevoRecordatorio({ ...nuevoRecordatorio, km_objetivo: e.target.value ? Number(e.target.value) : undefined })}
                  />
                </div>
                <p className="text-[11px] text-muted">
                  Debe completar al menos fecha objetivo o km objetivo.
                </p>
                <div className="flex justify-end gap-2 pt-2">
                  <Boton variante="secundario" type="button" onClick={() => setMostrarNuevoRecordatorio(false)}>Cancelar</Boton>
                  <Boton type="submit"><Plus className="h-4 w-4" /> Guardar</Boton>
                </div>
              </form>
            </Modal>
          )}
        </div>
      )}

      {/* Tab: Encuestas */}
      {tab === 'encuestas' && (
        <div className="space-y-5">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-[13px] font-semibold">Encuestas de satisfacción ({encuestas.length})</h3>
            <Boton onClick={() => setMostrarNuevaEncuesta(true)}>
              <Plus className="h-4 w-4" /> Nueva encuesta
            </Boton>
          </div>

          {cargando ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted" />
            </div>
          ) : encuestas.length === 0 ? (
            <Panel className="text-center py-12">
              <Star className="h-12 w-12 mx-auto mb-3 text-muted" />
              <p className="text-faint">No hay encuestas registradas</p>
              <p className="text-[11px] text-faint mt-1">Se crean al entregar el vehículo (1-5 estrellas)</p>
            </Panel>
          ) : (
            <div className="space-y-3">
              {encuestas.map((e) => (
                <EncuestaCard key={e.id} encuesta={e} />
              ))}
            </div>
          )}

          {/* Modal: Nueva encuesta */}
          {mostrarNuevaEncuesta && (
            <Modal onClose={() => setMostrarNuevaEncuesta(false)} titulo="Registrar encuesta de satisfacción">
              <form onSubmit={handleCrearEncuesta} className="space-y-4">
                <CampoTexto
                  id="enc-orden"
                  etiqueta="Orden ID *"
                  type="number"
                  min={1}
                  value={String(nuevaEncuesta.orden_id)}
                  onChange={e => setNuevaEncuesta({ ...nuevaEncuesta, orden_id: Number(e.target.value) })}
                  required
                  placeholder="ID de la orden entregada"
                />
                <div className="grid gap-4 sm:grid-cols-2">
                  <CampoSelect
                    id="enc-calificacion"
                    etiqueta="Calificación *"
                    value={String(nuevaEncuesta.calificacion)}
                    onChange={e => setNuevaEncuesta({ ...nuevaEncuesta, calificacion: Number(e.target.value) })}
                    required
                  >
                    <option value="5">⭐⭐⭐⭐⭐ Excelente (5)</option>
                    <option value="4">⭐⭐⭐⭐ Muy bien (4)</option>
                    <option value="3">⭐⭐⭐ Bien (3)</option>
                    <option value="2">⭐⭐ Regular (2)</option>
                    <option value="1">⭐ Malo (1)</option>
                  </CampoSelect>
                </div>
                <CampoAreaTexto
                  id="enc-comentario"
                  etiqueta="Comentario (opcional)"
                  value={nuevaEncuesta.comentario || ''}
                  onChange={e => setNuevaEncuesta({ ...nuevaEncuesta, comentario: e.target.value })}
                  rows={4}
                  placeholder="Comentario del cliente..."
                />
                <div className="flex justify-end gap-2 pt-2">
                  <Boton variante="secundario" type="button" onClick={() => setMostrarNuevaEncuesta(false)}>Cancelar</Boton>
                  <Boton type="submit"><Plus className="h-4 w-4" /> Guardar</Boton>
                </div>
              </form>
            </Modal>
          )}
        </div>
      )}
    </div>
  )
}

function RecordatorioCard({ recordatorio, onCumplir }: { recordatorio: Recordatorio; onCumplir: () => void }) {
  const urgente = (recordatorio.dias_restantes !== undefined && recordatorio.dias_restantes <= 3) ||
    (recordatorio.km_restantes !== undefined && recordatorio.km_restantes <= 500)

  return (
    <Panel className={urgente ? 'border-amber-500/30 bg-amber-500/5' : ''}>
      <div className="p-4 space-y-3">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className={`px-2 py-0.5 rounded text-[9px] font-semibold ${recordatorio.cumplido ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' : 'bg-sky-500/20 text-sky-400 border-sky-500/30'}`}>
                {recordatorio.cumplido ? 'Cumplido' : 'Pendiente'}
              </span>
              {urgente && !recordatorio.cumplido && (
                <span className="px-2 py-0.5 rounded text-[9px] font-semibold bg-negative/20 text-negative border-negative/30 animate-pulse">
                  URGENTE
                </span>
              )}
            </div>
            <p className="text-[13px] font-medium truncate">{recordatorio.descripcion}</p>
            <p className="text-[11px] text-muted">
              {recordatorio.vehiculo_placas} · {recordatorio.vehiculo_marca} {recordatorio.vehiculo_modelo}
            </p>
          </div>
          {!recordatorio.cumplido && (
            <Boton onClick={onCumplir}>
              <CheckCircle className="h-3.5 w-3.5" /> Marcar cumplido
            </Boton>
          )}
        </div>

        <div className="grid gap-3 sm:grid-cols-4 text-[11px]">
          <div>
            <p className="text-faint">Fecha objetivo</p>
            <p className="font-mono">{recordatorio.fecha_objetivo ? formatearFechaCorta(recordatorio.fecha_objetivo) : '—'}</p>
          </div>
          {recordatorio.dias_restantes !== undefined && (
            <div>
              <p className="text-faint">Días restantes</p>
              <p className={`font-mono tabular-nums ${recordatorio.dias_restantes <= 0 ? 'text-negative' : recordatorio.dias_restantes <= 3 ? 'text-amber-500' : ''}`}>
                {recordatorio.dias_restantes >= 0 ? recordatorio.dias_restantes : 'Vencido'}
              </p>
            </div>
          )}
          {recordatorio.km_objetivo && (
            <div>
              <p className="text-faint">Km objetivo</p>
              <p className="font-mono tabular-nums">{recordatorio.km_objetivo.toLocaleString()} km</p>
            </div>
          )}
          {recordatorio.km_restantes !== undefined && (
            <div>
              <p className="text-faint">Km restantes</p>
              <p className={`font-mono tabular-nums ${recordatorio.km_restantes <= 0 ? 'text-negative' : recordatorio.km_restantes <= 500 ? 'text-amber-500' : ''}`}>
                {recordatorio.km_restantes >= 0 ? recordatorio.km_restantes.toLocaleString() : 'Vencido'}
              </p>
            </div>
          )}
        </div>

        {recordatorio.servicio_nombre && (
          <div className="pt-2 border-t border-line">
            <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Servicio asociado</p>
            <p>{recordatorio.servicio_nombre}</p>
          </div>
        )}
      </div>
    </Panel>
  )
}

function EncuestaCard({ encuesta }: { encuesta: Encuesta }) {
  const estrellas = '⭐'.repeat(encuesta.calificacion) + '☆'.repeat(5 - encuesta.calificacion)

  return (
    <Panel>
      <div className="p-4 space-y-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex-1 min-w-0">
            <p className="text-[13px] font-medium truncate">Orden #{encuesta.orden_numero}</p>
            <p className="text-[11px] text-muted">{encuesta.cliente} · {encuesta.vehiculo}</p>
          </div>
          <span className="text-[18px] font-mono">{estrellas}</span>
        </div>
        <p className="text-[12px] text-muted">{encuesta.calificacion}/5 estrellas</p>
        {encuesta.comentario && (
          <div className="p-3 rounded-panel border border-line bg-white/[0.02] text-[11px] italic">
            "{encuesta.comentario}"
          </div>
        )}
        <p className="text-[10px] text-faint">
          Registrada: {formatearFechaCorta(encuesta.created_at.slice(0, 10))} {new Date(encuesta.created_at).toLocaleTimeString()}
        </p>
      </div>
    </Panel>
  )
}

function Modal({ onClose, titulo, children }: { onClose: () => void; titulo: string; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70" onClick={onClose}>
      <div className="w-full max-w-xl rounded-panel border border-line bg-panel p-5 max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        <header className="flex items-center justify-between mb-4">
          <h3 className="text-[15px] font-semibold">{titulo}</h3>
          <button onClick={onClose} className="p-1 rounded hover:bg-white/[0.04]">
            <X className="h-5 w-5" />
          </button>
        </header>
        {children}
      </div>
    </div>
  )
}