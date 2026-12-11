/** Módulo Autos de Cortesía (Bloque 6 - Panel Premium Admin). */

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowLeft,
  Car,
  Loader2,
  Plus,
  RefreshCw,
  RotateCcw,
  Truck,
  X,
} from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { listarAutosCortesia, listarPrestamosCortesia, crearAutoCortesia, crearPrestamoCortesia, devolverPrestamoCortesia } from '../../services/dashboard'
import type { AutoCortesia, PrestamoCortesia, PrestamoCreate, PrestamoDevolucion } from '../../types/dashboard'
import { mensajeDeError } from '../../services/errores'
import { formatearFechaCorta as fmtFecha } from '../../lib/formato'

function AutosCortesiaComponent() {
  const [tab, setTab] = useState<'flota' | 'prestamos'>('flota')
  const [autos, setAutos] = useState<AutoCortesia[]>([])
  const [prestamos, setPrestamos] = useState<PrestamoCortesia[]>([])
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [mostrarNuevoAuto, setMostrarNuevoAuto] = useState(false)
  const [mostrarNuevoPrestamo, setMostrarNuevoPrestamo] = useState(false)
  const [devolverPrestamoId, setDevolverPrestamoId] = useState<number | null>(null)

  const [nuevoAuto, setNuevoAuto] = useState<Partial<AutoCortesia>>({
    placas: '',
    marca: '',
    modelo: '',
    anio: 0,
    color: '',
    kilometraje_actual: 0,
    disponible: true,
    notas: '',
  })

  const [nuevoPrestamo, setNuevoPrestamo] = useState<PrestamoCreate>({
    auto_cortesia_id: 0,
    cliente_id: 0,
    orden_id: undefined,
    fecha_regreso_estimada: undefined,
    km_salida: 0,
    nivel_combustible_salida: undefined,
    danos_salida: '',
  })

  const [devolucion, setDevolucion] = useState<PrestamoDevolucion>({
    km_regreso: 0,
    nivel_combustible_regreso: undefined,
    danos_regreso: '',
  })

  const cargar = async () => {
    setCargando(true)
    setError(null)
    try {
      const [flota, prestamosActivos] = await Promise.all([
        listarAutosCortesia(),
        listarPrestamosCortesia(true),
      ])
      setAutos(flota)
      setPrestamos(prestamosActivos)
    } catch (err) {
      setError(mensajeDeError(err, 'No se pudieron cargar los datos'))
    } finally {
      setCargando(false)
    }
  }

  useEffect(() => {
    cargar()
  }, [])

  const handleCrearAuto = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      const payload = {
        placas: (nuevoAuto.placas ?? '').trim().toUpperCase(),
        marca: (nuevoAuto.marca ?? '').trim(),
        modelo: (nuevoAuto.modelo ?? '').trim(),
        anio: nuevoAuto.anio && Number(nuevoAuto.anio) >= 1900 ? Number(nuevoAuto.anio) : null,
        color: nuevoAuto.color?.trim() || null,
        kilometraje_actual: Number(nuevoAuto.kilometraje_actual ?? 0),
        disponible: Boolean(nuevoAuto.disponible ?? true),
        notas: nuevoAuto.notas?.trim() || null,
      }
      await crearAutoCortesia(payload as AutoCortesia)
      setMostrarNuevoAuto(false)
      setNuevoAuto({ placas: '', marca: '', modelo: '', anio: 0, color: '', kilometraje_actual: 0, disponible: true, notas: '' })
      await cargar()
    } catch (err) {
      setError(mensajeDeError(err, 'Error al crear auto'))
    }
  }

  const handleCrearPrestamo = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!nuevoPrestamo.auto_cortesia_id || !nuevoPrestamo.cliente_id || nuevoPrestamo.km_salida < 0) {
      setError('Complete auto, cliente y km de salida válido')
      return
    }
    try {
      await crearPrestamoCortesia({
        ...nuevoPrestamo,
        danos_salida: nuevoPrestamo.danos_salida?.trim() || undefined,
      })
      setMostrarNuevoPrestamo(false)
      setNuevoPrestamo({ auto_cortesia_id: 0, cliente_id: 0, km_salida: 0, danos_salida: '' })
      await cargar()
    } catch (err) {
      setError(mensajeDeError(err, 'Error al crear préstamo'))
    }
  }

  const handleDevolver = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!devolverPrestamoId || !devolucion.km_regreso) {
      setError('Complete km de regreso')
      return
    }
    try {
      await devolverPrestamoCortesia(devolverPrestamoId, devolucion)
      setDevolverPrestamoId(null)
      setDevolucion({ km_regreso: 0, nivel_combustible_regreso: undefined, danos_regreso: '' })
      await cargar()
    } catch (err) {
      setError(mensajeDeError(err, 'Error al devolver préstamo'))
    }
  }

  const autosDisponibles = autos.filter(a => a.disponible)

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Administración"
        titulo="Autos de Cortesía"
        descripcion="Flota del taller y préstamos a clientes VIP"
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

      <div className="border-b border-line">
        <nav className="flex gap-1" role="tablist">
          {[
            { id: 'flota', label: 'Flota', icon: <Car className="h-4 w-4" /> },
            { id: 'prestamos', label: 'Préstamos activos', icon: <Truck className="h-4 w-4" /> },
          ].map((t) => (
            <button
              key={t.id}
              role="tab"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id as 'flota' | 'prestamos')}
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

      {tab === 'flota' && (
        <div className="space-y-5">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-[13px] font-semibold">Flota de autos de cortesía ({autos.length})</h3>
            <Boton onClick={() => setMostrarNuevoAuto(true)}>
              <Plus className="h-4 w-4" /> Nuevo auto
            </Boton>
          </div>

          {cargando ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted" />
            </div>
          ) : autos.length === 0 ? (
            <Panel className="text-center py-12">
              <Car className="h-12 w-12 mx-auto mb-3 text-muted" />
              <p className="text-faint">No hay autos registrados</p>
              <Boton onClick={() => setMostrarNuevoAuto(true)} className="mt-4">
                <Plus className="h-3.5 w-3.5" /> Agregar primer auto
              </Boton>
            </Panel>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {autos.map((auto) => (
                <AutoCard key={auto.id} auto={auto} prestamoActual={prestamos.find(p => p.id === auto.prestamo_actual_id)} />
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'prestamos' && (
        <div className="space-y-5">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-[13px] font-semibold">Préstamos activos ({prestamos.length})</h3>
            <Boton
              onClick={() => {
                if (autosDisponibles.length === 0) {
                  setError('No hay autos disponibles para prestar')
                  return
                }
                setNuevoPrestamo({
                  ...nuevoPrestamo,
                  auto_cortesia_id: autosDisponibles[0].id,
                })
                setMostrarNuevoPrestamo(true)
              }}
              disabled={autosDisponibles.length === 0}
            >
              <Plus className="h-4 w-4" /> Nuevo préstamo
            </Boton>
          </div>

          {cargando ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted" />
            </div>
          ) : prestamos.length === 0 ? (
            <Panel className="text-center py-12">
              <Truck className="h-12 w-12 mx-auto mb-3 text-muted" />
              <p className="text-faint">No hay préstamos activos</p>
            </Panel>
          ) : (
            <div className="space-y-3">
              {prestamos.map((p) => (
                <PrestamoCard
                  key={p.id}
                  prestamo={p}
                  onDevolver={() => {
                    setDevolverPrestamoId(p.id)
                    setDevolucion({ km_regreso: 0, nivel_combustible_regreso: undefined, danos_regreso: '' })
                  }}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {mostrarNuevoAuto && (
        <Modal onClose={() => setMostrarNuevoAuto(false)} titulo="Registrar auto de cortesía">
          <form onSubmit={handleCrearAuto} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <CampoTexto id="auto-placas" etiqueta="Placas *" value={nuevoAuto.placas || ''} onChange={e => setNuevoAuto({ ...nuevoAuto, placas: e.target.value })} required />
              <CampoTexto id="auto-marca" etiqueta="Marca *" value={nuevoAuto.marca || ''} onChange={e => setNuevoAuto({ ...nuevoAuto, marca: e.target.value })} required />
              <CampoTexto id="auto-modelo" etiqueta="Modelo *" value={nuevoAuto.modelo || ''} onChange={e => setNuevoAuto({ ...nuevoAuto, modelo: e.target.value })} required />
              <CampoTexto id="auto-anio" etiqueta="Año" type="number" min={1990} max={new Date().getFullYear() + 1} value={nuevoAuto.anio ? String(nuevoAuto.anio) : ''} onChange={e => setNuevoAuto({ ...nuevoAuto, anio: e.target.value ? Number(e.target.value) : undefined })} />
              <CampoTexto id="auto-color" etiqueta="Color" value={nuevoAuto.color || ''} onChange={e => setNuevoAuto({ ...nuevoAuto, color: e.target.value })} />
              <CampoTexto id="auto-km" etiqueta="Kilometraje actual" type="number" min={0} value={String(nuevoAuto.kilometraje_actual || 0)} onChange={e => setNuevoAuto({ ...nuevoAuto, kilometraje_actual: Number(e.target.value) })} />
            </div>
            <CampoAreaTexto id="auto-notas" etiqueta="Notas" value={nuevoAuto.notas || ''} onChange={e => setNuevoAuto({ ...nuevoAuto, notas: e.target.value })} rows={3} />
            <div className="flex justify-end gap-2 pt-2">
              <Boton variante="secundario" type="button" onClick={() => setMostrarNuevoAuto(false)}>Cancelar</Boton>
              <Boton type="submit"><Plus className="h-4 w-4" /> Guardar</Boton>
            </div>
          </form>
        </Modal>
      )}

      {mostrarNuevoPrestamo && (
        <Modal onClose={() => setMostrarNuevoPrestamo(false)} titulo="Nuevo préstamo de cortesía">
          <form onSubmit={handleCrearPrestamo} className="space-y-4">
            <CampoSelect
              id="prestamo-auto"
              etiqueta="Auto de cortesía *"
              value={String(nuevoPrestamo.auto_cortesia_id)}
              onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, auto_cortesia_id: Number(e.target.value) })}
              required
            >
              <option value="">Seleccione auto</option>
              {autosDisponibles.map(a => (
                <option key={a.id} value={a.id}>{a.placas} · {a.marca} {a.modelo} ({a.kilometraje_actual.toLocaleString()} km)</option>
              ))}
            </CampoSelect>
            <CampoTexto
              id="prestamo-cliente"
              etiqueta="Cliente ID *"
              type="number"
              min={1}
              value={String(nuevoPrestamo.cliente_id)}
              onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, cliente_id: Number(e.target.value) })}
              required
              placeholder="ID del cliente VIP"
            />
            <CampoTexto
              id="prestamo-orden"
              etiqueta="Orden ID (opcional)"
              type="number"
              min={1}
              value={String(nuevoPrestamo.orden_id || '')}
              onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, orden_id: e.target.value ? Number(e.target.value) : undefined })}
            />
            <CampoTexto
              id="prestamo-km"
              etiqueta="Kilometraje de salida *"
              type="number"
              min={0}
              value={String(nuevoPrestamo.km_salida)}
              onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, km_salida: Number(e.target.value) })}
              required
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <CampoTexto
                id="prestamo-combustible"
                etiqueta="Combustible salida (%)"
                type="number"
                min={0}
                max={100}
                value={String(nuevoPrestamo.nivel_combustible_salida || '')}
                onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, nivel_combustible_salida: e.target.value ? Number(e.target.value) : undefined })}
              />
              <CampoTexto
                id="prestamo-fecha-estimada"
                etiqueta="Fecha regreso estimada"
                type="datetime-local"
                value={nuevoPrestamo.fecha_regreso_estimada || ''}
                onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, fecha_regreso_estimada: e.target.value || undefined })}
              />
            </div>
            <CampoAreaTexto
              id="prestamo-danos"
              etiqueta="Daños a la salida"
              value={nuevoPrestamo.danos_salida || ''}
              onChange={e => setNuevoPrestamo({ ...nuevoPrestamo, danos_salida: e.target.value })}
              rows={3}
              placeholder="Describa daños preexistentes (rayones, golpes, etc.)"
            />
            <div className="flex justify-end gap-2 pt-2">
              <Boton variante="secundario" type="button" onClick={() => setMostrarNuevoPrestamo(false)}>Cancelar</Boton>
              <Boton type="submit"><Plus className="h-4 w-4" /> Crear préstamo</Boton>
            </div>
          </form>
        </Modal>
      )}

      {devolverPrestamoId && (
        <Modal onClose={() => { setDevolverPrestamoId(null); setDevolucion({ km_regreso: 0, nivel_combustible_regreso: undefined, danos_regreso: '' }) }} titulo="Devolver préstamo">
          <form onSubmit={handleDevolver} className="space-y-4">
            <p className="text-[12px] text-muted">Complete los datos al recibir el auto de regreso.</p>
            <CampoTexto
              id="dev-km"
              etiqueta="Kilometraje de regreso *"
              type="number"
              min={0}
              value={String(devolucion.km_regreso)}
              onChange={e => setDevolucion({ ...devolucion, km_regreso: Number(e.target.value) })}
              required
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <CampoTexto
                id="dev-combustible"
                etiqueta="Combustible regreso (%)"
                type="number"
                min={0}
                max={100}
                value={String(devolucion.nivel_combustible_regreso || '')}
                onChange={e => setDevolucion({ ...devolucion, nivel_combustible_regreso: e.target.value ? Number(e.target.value) : undefined })}
              />
            </div>
            <CampoAreaTexto
              id="dev-danos"
              etiqueta="Daños al regreso"
              value={devolucion.danos_regreso || ''}
              onChange={e => setDevolucion({ ...devolucion, danos_regreso: e.target.value })}
              rows={3}
              placeholder="Nuevos daños detectados al recibir el auto"
            />
            <div className="flex justify-end gap-2 pt-2">
              <Boton variante="secundario" type="button" onClick={() => setDevolverPrestamoId(null)}>Cancelar</Boton>
              <Boton type="submit"><RotateCcw className="h-4 w-4" /> Confirmar devolución</Boton>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}

function AutoCard({ auto, prestamoActual }: { auto: AutoCortesia; prestamoActual?: PrestamoCortesia }) {
  return (
    <Panel className={!auto.disponible ? 'border-amber-500/30 bg-amber-500/5' : ''}>
      <PanelCabecera
        titulo={`${auto.marca} ${auto.modelo} ${auto.anio ?? ''}`}
        descripcion={auto.placas}
        extra={
          <span className={`px-2 py-0.5 rounded text-[9px] font-semibold ${auto.disponible ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border-amber-500/30'}`}>
            {auto.disponible ? 'Disponible' : 'Prestado'}
          </span>
        }
      />
      <div className="p-4 space-y-3">
        <div className="grid gap-2 text-[11px]">
          <div className="flex justify-between">
            <span className="text-faint">Kilometraje</span>
            <span className="font-mono tabular-nums">{auto.kilometraje_actual.toLocaleString()} km</span>
          </div>
          <div className="flex justify-between">
            <span className="text-faint">Color</span>
            <span>{auto.color ?? '—'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-faint">Año</span>
            <span>{auto.anio ?? '—'}</span>
          </div>
        </div>
        {prestamoActual && (
          <div className="pt-3 border-t border-line space-y-1 text-[11px]">
            <p className="font-medium text-amber-400">Préstamo activo</p>
            <p>Cliente: {prestamoActual.cliente_nombre}</p>
            <p>Salida: {fmtFecha(prestamoActual.fecha_salida.slice(0, 10))}</p>
            {prestamoActual.fecha_regreso_estimada && (
              <p>Regreso estimado: {fmtFecha(prestamoActual.fecha_regreso_estimada.slice(0, 10))}</p>
            )}
            <p>Km salida: {prestamoActual.km_salida.toLocaleString()}</p>
          </div>
        )}
        {auto.notas && (
          <div className="pt-3 text-[11px] text-muted italic border-t border-line">
            {auto.notas}
          </div>
        )}
      </div>
    </Panel>
  )
}

function PrestamoCard({ prestamo, onDevolver }: { prestamo: PrestamoCortesia; onDevolver: () => void }) {
  const kmRecorridos = prestamo.km_recorridos ?? (prestamo.km_regreso && prestamo.km_salida ? prestamo.km_regreso - prestamo.km_salida : null)
  const vencido = prestamo.vencido

  return (
    <Panel className={vencido ? 'border-negative/30 bg-negative/5' : ''}>
      <PanelCabecera
        titulo={`${prestamo.auto_marca} ${prestamo.auto_modelo} · ${prestamo.auto_placas}`}
        descripcion={`Cliente: ${prestamo.cliente_nombre}`}
        extra={
          <span className={`px-2 py-0.5 rounded text-[9px] font-semibold ${vencido ? 'bg-negative/20 text-negative border-negative/30' : 'bg-sky-500/20 text-sky-400 border-sky-500/30'}`}>
            {vencido ? 'VENCIDO' : 'Activo'}
          </span>
        }
      />
      <div className="p-4 space-y-3">
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Salida</p>
            <p className="font-mono">{fmtFecha(prestamo.fecha_salida.slice(0, 10))} {new Date(prestamo.fecha_salida).toLocaleTimeString()}</p>
          </div>
          <div>
            <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Km salida</p>
            <p className="font-mono tabular-nums">{prestamo.km_salida.toLocaleString()} km</p>
          </div>
          <div>
            <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Comb. salida</p>
            <p>{prestamo.nivel_combustible_salida ?? '—'}%</p>
          </div>
        </div>
        {prestamo.fecha_regreso_estimada && (
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Regreso estimado</p>
              <p className="font-mono">{fmtFecha(prestamo.fecha_regreso_estimada.slice(0, 10))}</p>
            </div>
            {kmRecorridos !== null && (
              <div>
                <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Km recorridos</p>
                <p className="font-mono tabular-nums">{kmRecorridos.toLocaleString()} km</p>
              </div>
            )}
          </div>
        )}
        {prestamo.danos_salida && (
          <div className="p-3 rounded-panel border border-line bg-white/[0.02] text-[11px]">
            <p className="font-medium mb-1">Daños a la salida:</p>
            <p className="text-muted">{prestamo.danos_salida}</p>
          </div>
        )}
        <div className="flex justify-end pt-2">
          <Boton onClick={onDevolver} variante={vencido ? 'primario' : 'secundario'}>
            <RotateCcw className="h-3.5 w-3.5" /> Devolver auto
          </Boton>
        </div>
      </div>
    </Panel>
  )
}

function Modal({ onClose, titulo, children }: { onClose: () => void; titulo: string; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70" onClick={onClose}>
      <div className="w-full max-w-2xl rounded-panel border border-line bg-panel p-5 max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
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

export { AutosCortesiaComponent as AutosCortesia }