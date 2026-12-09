import { useEffect, useState, useMemo, useCallback } from 'react'
import { Navigate } from 'react-router-dom'
import { Calendar, ChevronLeft, ChevronRight, Loader2, Plus, Truck, X } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { useAuth } from '../../context/useAuth'
import { listarClientes } from '../../services/clientes'
import { listarVehiculos } from '../../services/vehiculos'
import {
  listarCitas,
  crearCita,
  cancelarCita,
  convertirEnOrden,
  listarMarcas,
  listarModelos,
  type CitaOut,
  type CatalogoMarca,
  type CatalogoModelo,
} from '../../services/citas'
import { mensajeDeError } from '../../services/errores'
import type { Cliente } from '../../types/clientes'
import type { Vehiculo } from '../../types/vehiculos'
import { format, startOfWeek, endOfWeek, addDays, isBefore, parseISO } from 'date-fns'
import { es } from 'date-fns/locale'

const ESTADOS_CITA = [
  { valor: 'Agendada', etiqueta: 'Agendada', color: 'border-slate-500/30 bg-slate-500/10 text-slate-300' },
  { valor: 'Confirmada', etiqueta: 'Confirmada', color: 'border-positive/25 bg-positive/10 text-positive' },
  { valor: 'Cumplida', etiqueta: 'Cumplida', color: 'border-violet-400/25 bg-violet-400/10 text-violet-300' },
  { valor: 'No_asistio', etiqueta: 'No asistió', color: 'border-amber-400/25 bg-amber-400/10 text-amber-300' },
  { valor: 'Cancelada', etiqueta: 'Cancelada', color: 'border-negative/25 bg-negative/10 text-negative' },
] as const

function getEstadoInfo(estado: string) {
  return ESTADOS_CITA.find(e => e.valor === estado) ?? ESTADOS_CITA[0]
}

/** Barra lateral de color por estado en cada tarjeta de cita. */
const BARRA_CITA: Record<string, string> = {
  Agendada: 'bg-slate-400',
  Confirmada: 'bg-positive',
  Cumplida: 'bg-violet-400',
  No_asistio: 'bg-amber-400',
  Cancelada: 'bg-negative',
}

export function Citas() {
  const { usuario } = useAuth()
  const puedeGestionar = usuario?.rol === 'Administrador' || usuario?.rol === 'Recepcion'

  // Semana actual
  const [semanaInicio, setSemanaInicio] = useState(() => startOfWeek(new Date(), { weekStartsOn: 1 }))
  const [citas, setCitas] = useState<CitaOut[]>([])
  const [error, setError] = useState<string | null>(null)

  // Formulario rápido
  const [mostrarFormulario, setMostrarFormulario] = useState(false)
  const [clientes, setClientes] = useState<Cliente[]>([])
  const [vehiculos, setVehiculos] = useState<Vehiculo[]>([])
  const [marcas, setMarcas] = useState<CatalogoMarca[]>([])
  const [modelos, setModelos] = useState<CatalogoModelo[]>([])

  const [formClienteId, setFormClienteId] = useState('')
  const [formVehiculoId, setFormVehiculoId] = useState('')
  const [formMarca, setFormMarca] = useState('')
  const [formModeloId, setFormModeloId] = useState<string | null>(null)
  const [formFecha, setFormFecha] = useState(format(new Date(), 'yyyy-MM-dd'))
  const [formHora, setFormHora] = useState('09:00')
  const [formDuracion, setFormDuracion] = useState('60')
  const [formMotivo, setFormMotivo] = useState('')
  const [formRecogida, setFormRecogida] = useState(false)
  const [formAutoCortesia, setFormAutoCortesia] = useState(false)

  const [guardando, setGuardando] = useState(false)
  const [errorForm, setErrorForm] = useState<string | null>(null)

  // Cargar clientes y marcas al montar
  useEffect(() => {
    Promise.all([
      listarClientes({ limit: 100 }).catch(() => []),
      listarMarcas({ solo_activas: true }).catch(() => []),
    ]).then(([cli, mar]) => {
      setClientes(cli)
      setMarcas(mar)
    })
  }, [])

  // Cargar vehículos al cambiar cliente
  useEffect(() => {
    if (!formClienteId) {
      setVehiculos([])
      setFormVehiculoId('')
      return
    }
    listarVehiculos({ cliente_id: Number(formClienteId), limit: 50 })
      .then(setVehiculos)
      .catch(() => setVehiculos([]))
  }, [formClienteId])

  // Cargar modelos al cambiar marca
  useEffect(() => {
    const marcaSel = marcas.find(m => m.nombre.toLowerCase() === formMarca.toLowerCase())
    if (!marcaSel) {
      setModelos([])
      setFormModeloId(null)
      return
    }
    listarModelos({ marca_id: marcaSel.id, solo_activos: true })
      .then(setModelos)
      .catch(() => setModelos([]))
  }, [formMarca, marcas])

  // Al seleccionar modelo del catálogo
  const handleModeloChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const id = e.target.value ? Number(e.target.value) : null
    setFormModeloId(id ? String(id) : null)
    if (id) {
      const m = modelos.find(mod => mod.id === id)
      if (m) {
        const marcaCat = marcas.find(mar => mar.id === m.marca_id)
        if (marcaCat) setFormMarca(marcaCat.nombre)
      }
    }
  }

  // Cargar citas de la semana
  const cargarCitas = useCallback(async () => {
    setError(null)
    const semanaFin = endOfWeek(semanaInicio, { weekStartsOn: 1 })
    try {
      const datos = await listarCitas({
        desde: semanaInicio.toISOString(),
        hasta: semanaFin.toISOString(),
        incluir_inactivos: false,
        limit: 100,
      })
      setCitas(datos)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudieron cargar las citas'))
    }
  }, [semanaInicio])

  useEffect(() => { void cargarCitas() }, [cargarCitas])

  // Agrupar citas por día
  const citasPorDia = useMemo(() => {
    const mapa: Record<string, CitaOut[]> = {}
    for (let i = 0; i < 7; i++) {
      const dia = addDays(semanaInicio, i)
      const clave = format(dia, 'yyyy-MM-dd')
      mapa[clave] = []
    }
    for (const cita of citas) {
      if (!cita.fecha_hora) continue
      const dia = format(parseISO(cita.fecha_hora), 'yyyy-MM-dd')
      if (mapa[dia]) mapa[dia].push(cita)
    }
    // Ordenar por hora
    Object.values(mapa).forEach(arr => arr.sort((a, b) => parseISO(a.fecha_hora).getTime() - parseISO(b.fecha_hora).getTime()))
    return mapa
  }, [citas, semanaInicio])

  // Navegación de semana
  const semanaAnterior = () => setSemanaInicio(addDays(semanaInicio, -7))
  const semanaSiguiente = () => setSemanaInicio(addDays(semanaInicio, 7))
  const irAHoy = () => setSemanaInicio(startOfWeek(new Date(), { weekStartsOn: 1 }))

  // Acciones
  const handleCrearCita = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorForm(null)
    if (!formClienteId || !formVehiculoId || !formFecha || !formHora || !formMotivo.trim()) {
      setErrorForm('Completa cliente, vehículo, fecha, hora y motivo')
      return
    }
    const vehiculo = vehiculos.find(v => v.id === Number(formVehiculoId))
    if (!vehiculo) { setErrorForm('Vehículo no encontrado'); return }
    if (vehiculo.cliente_id !== Number(formClienteId)) { setErrorForm('El vehículo no pertenece al cliente seleccionado'); return }

    setGuardando(true)
    try {
      const fechaHora = new Date(`${formFecha}T${formHora}`)
      if (isBefore(fechaHora, new Date())) { setErrorForm('La fecha/hora no puede estar en el pasado'); return }

      await crearCita({
        cliente_id: Number(formClienteId),
        vehiculo_id: Number(formVehiculoId),
        fecha_hora: fechaHora.toISOString(),
        duracion_min: Number(formDuracion),
        motivo: formMotivo.trim(),
        recogida_domicilio: formRecogida,
        requiere_auto_cortesia: formAutoCortesia,
      })
      setMostrarFormulario(false)
      resetForm()
      await cargarCitas()
    } catch (fallo) {
      setErrorForm(mensajeDeError(fallo, 'No se pudo crear la cita'))
    } finally {
      setGuardando(false)
    }
  }

  const handleConvertir = async (cita: CitaOut) => {
    // Validar antes de llamar al backend: la orden requiere cliente y vehículo
    if (!cita.cliente_id || !cita.vehiculo_id) {
      setError('Esta cita no tiene cliente o vehículo asignado; edítala antes de convertirla en orden.')
      return
    }
    if (!confirm('¿Convertir esta cita en orden de servicio (estado Recibido)?')) return
    try {
      await convertirEnOrden(cita.id)
      await cargarCitas()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo convertir la cita'))
    }
  }

  const handleCancelar = async (citaId: number) => {
    const motivo = prompt('Motivo de la cancelación (obligatorio):')
    if (!motivo?.trim()) return
    try {
      await cancelarCita(citaId, { motivo: motivo.trim() })
      await cargarCitas()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo cancelar la cita'))
    }
  }

  const resetForm = () => {
    setFormClienteId('')
    setFormVehiculoId('')
    setFormMarca('')
    setFormModeloId(null)
    setFormFecha(format(new Date(), 'yyyy-MM-dd'))
    setFormHora('09:00')
    setFormDuracion('60')
    setFormMotivo('')
    setFormRecogida(false)
    setFormAutoCortesia(false)
    setErrorForm(null)
  }

  if (!puedeGestionar) return <Navigate to="/dashboard" replace />

  const hoy = format(new Date(), 'yyyy-MM-dd')
  const diasSemana = Array.from({ length: 7 }, (_, i) => addDays(semanaInicio, i))

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Recepción"
        titulo="Agenda de citas"
        descripcion={`Semana del ${format(semanaInicio, 'd MMM', { locale: es })} – ${format(endOfWeek(semanaInicio, { weekStartsOn: 1 }), 'd MMM yyyy', { locale: es })}`}
        acciones={
          <>
            <button onClick={semanaAnterior} className={clasesBoton('secundario')} title="Semana anterior">
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            <button onClick={irAHoy} className={clasesBoton('secundario')} title="Esta semana">
              <Calendar className="h-3.5 w-3.5" />
            </button>
            <button onClick={semanaSiguiente} className={clasesBoton('secundario')} title="Semana siguiente">
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
            <button onClick={() => { resetForm(); setMostrarFormulario(true) }} className={clasesBoton('primario')}>
              <Plus className="h-3.5 w-3.5" />
              Nueva cita
            </button>
          </>
        }
      />

      {error && (
        <div role="alert" className="rounded-panel border border-negative/30 bg-negative/10 px-4 py-3 text-[12px] text-negative shadow-[0_12px_28px_-18px_rgba(248,113,113,0.5)]">
          {error}
        </div>
      )}

      {/* Formulario rápido */}
      {mostrarFormulario && (
        <Panel className="animate-[panel-entrada_180ms_ease-out] shadow-[0_18px_40px_-24px_rgba(0,0,0,0.65)]">
          <PanelCabecera titulo="Nueva cita rápida" descripcion="Selecciona cliente y vehículo; si el cliente es VIP se sugiere recogida y auto de cortesía." />
          <form onSubmit={handleCrearCita} className="p-4 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <CampoSelect
                id="cita-cliente"
                etiqueta="Cliente *"
                value={formClienteId}
                onChange={e => setFormClienteId(e.target.value)}
                disabled={guardando}
              >
                <option value="">Selecciona cliente</option>
                {clientes.map(c => (
                  <option key={c.id} value={c.id}>{c.nombre} · {c.categoria}</option>
                ))}
              </CampoSelect>

              <CampoSelect
                id="cita-vehiculo"
                etiqueta="Vehículo *"
                value={formVehiculoId}
                onChange={e => setFormVehiculoId(e.target.value)}
                disabled={guardando || !formClienteId}
              >
                <option value="">Selecciona vehículo</option>
                {vehiculos.map(v => (
                  <option key={v.id} value={v.id}>{v.placas} · {v.marca} {v.modelo}</option>
                ))}
              </CampoSelect>

              <CampoTexto
                id="cita-fecha"
                etiqueta="Fecha *"
                type="date"
                value={formFecha}
                onChange={e => setFormFecha(e.target.value)}
                min={format(new Date(), 'yyyy-MM-dd')}
                disabled={guardando}
              />

              <CampoTexto
                id="cita-hora"
                etiqueta="Hora *"
                type="time"
                value={formHora}
                onChange={e => setFormHora(e.target.value)}
                disabled={guardando}
              />

              <CampoSelect
                id="cita-duracion"
                etiqueta="Duración (min)"
                value={formDuracion}
                onChange={e => setFormDuracion(e.target.value)}
                disabled={guardando}
              >
                <option value="30">30</option>
                <option value="60">60</option>
                <option value="90">90</option>
                <option value="120">120</option>
              </CampoSelect>

              {/* Marca/Modelo opcional */}
              <div className="sm:col-span-2">
                <CampoSelect
                  id="cita-marca"
                  etiqueta="Marca (catálogo)"
                  value={formMarca}
                  onChange={e => setFormMarca(e.target.value)}
                  disabled={guardando}
                >
                  <option value="">Sin especificar</option>
                  {marcas.map(m => <option key={m.id} value={m.nombre}>{m.nombre}</option>)}
                </CampoSelect>
              </div>

              <div className="sm:col-span-2">
                <CampoSelect
                  id="cita-modelo"
                  etiqueta="Modelo (catálogo)"
                  value={formModeloId ?? ''}
                  onChange={handleModeloChange}
                  disabled={guardando || !formMarca}
                >
                  <option value="">Selecciona modelo</option>
                  {modelos.map(m => <option key={m.id} value={m.id}>{m.nombre} {m.tipo_carroceria && `· ${m.tipo_carroceria}`}</option>)}
                </CampoSelect>
              </div>

              <CampoTexto
                id="cita-motivo"
                etiqueta="Motivo *"
                value={formMotivo}
                onChange={e => setFormMotivo(e.target.value)}
                placeholder="Ej. Servicio mayor, ruido suspensión, diagnóstico..."
                maxLength={255}
                disabled={guardando}
              />
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <label className="flex items-center gap-2 text-[12px]">
                <input type="checkbox" checked={formRecogida} onChange={e => setFormRecogida(e.target.checked)} className="h-3.5 w-3.5 rounded border-line bg-white/5 text-amber-500" />
                Recogida a domicilio
              </label>
              <label className="flex items-center gap-2 text-[12px]">
                <input type="checkbox" checked={formAutoCortesia} onChange={e => setFormAutoCortesia(e.target.checked)} className="h-3.5 w-3.5 rounded border-line bg-white/5 text-amber-500" />
                Requiere auto de cortesía
              </label>
            </div>

            {errorForm && <p className="text-[12px] text-negative">{errorForm}</p>}

            <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end pt-2">
              <button type="button" onClick={() => { setMostrarFormulario(false); resetForm() }} className={clasesBoton('secundario')}>Cancelar</button>
              <Boton type="submit" disabled={guardando}>{guardando ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Crear cita'}</Boton>
            </div>
          </form>
        </Panel>
      )}

      {/* Vista semanal */}
      <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5">
        {diasSemana.map(dia => {
          const clave = format(dia, 'yyyy-MM-dd')
          const citasDia = citasPorDia[clave] ?? []
          const esHoy = clave === hoy
          return (
            <div key={clave} className={`relative overflow-hidden rounded-panel border bg-panel shadow-[0_12px_28px_-22px_rgba(0,0,0,0.8)] transition-all duration-200 hover:-translate-y-1 hover:shadow-[0_22px_44px_-22px_rgba(0,0,0,0.9)] ${esHoy ? 'border-amber-400/60 ring-1 ring-amber-400/30 shadow-[0_0_30px_-6px_rgba(245,158,11,0.4)] hover:border-amber-400/80' : 'border-line hover:border-line-strong'}`}>
              {esHoy && (
                <span aria-hidden="true" className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-amber-400 to-transparent" />
              )}
              <div className={`px-3 py-2.5 text-center text-[11px] font-semibold uppercase tracking-[0.08em] ${esHoy ? 'bg-gradient-to-r from-amber-400/15 via-amber-400/10 to-amber-400/5 text-amber-300' : 'bg-white/[0.03] text-muted'}`}>
                {format(dia, 'EEEE d MMM', { locale: es })}
                {esHoy && <span className="ml-1.5 rounded-full bg-amber-400 px-1.5 py-0.5 text-[9px] font-bold tracking-wide text-slate-950 uppercase shadow-[0_0_12px_rgba(245,158,11,0.5)]">Hoy</span>}
              </div>
              <div className="max-h-[500px] space-y-2 overflow-y-auto p-2">
                {citasDia.length === 0 ? (
                  <div className="rounded-[6px] border border-dashed border-line bg-white/[0.015] py-4">
                    <p className="text-center text-[11px] text-faint">Sin citas</p>
                  </div>
                ) : (
                  citasDia.map(cita => {
                    const info = getEstadoInfo(cita.estado)
                    const fechaCita = cita.fecha_hora ? parseISO(cita.fecha_hora) : null
                    const hora = fechaCita ? format(fechaCita, 'HH:mm') : '—'
                    const fin = fechaCita ? format(fechaCita.getTime() + (cita.duracion_min ?? 60) * 60000, 'HH:mm') : '—'
                    return (
                      <div key={cita.id} className="relative overflow-hidden rounded-panel border border-line bg-white/[0.02] p-2.5 pl-3 text-[11px] shadow-[0_8px_20px_-18px_rgba(0,0,0,0.8)] transition-all duration-200 hover:-translate-y-0.5 hover:border-line-strong hover:bg-white/[0.06] hover:shadow-[0_16px_30px_-18px_rgba(0,0,0,0.85)]">
                        <span aria-hidden="true" className={`absolute inset-y-2 left-0 w-[3px] rounded-full ${BARRA_CITA[cita.estado] ?? 'bg-white/20'}`} />
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0 flex-1">
                            <p className="truncate font-semibold text-foreground">{cita.vehiculo_marca} {cita.vehiculo_modelo}</p>
                            <p className="truncate text-faint">{cita.cliente_nombre} · {cita.vehiculo_placas}</p>
                            <p className="mt-0.5 font-mono text-[10px] tabular-nums tracking-wide text-faint">{hora} – {fin} · {cita.duracion_min} min</p>
                            {cita.motivo && <p className="mt-1 line-clamp-1 text-[10px] text-muted">{cita.motivo}</p>}
                          </div>
                          <span className={`inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-[10px] font-medium ${info.color}`}>
                            {info.etiqueta}
                          </span>
                        </div>

                        {cita.estado === 'Agendada' || cita.estado === 'Confirmada' ? (
                          <div className="mt-2 flex gap-1.5">
                            <Boton onClick={() => handleConvertir(cita)} className="flex-1 text-[11px] py-1.5">
                              <Truck className="h-3 w-3" /> Llegó el auto
                            </Boton>
                            <Boton variante="secundario" onClick={() => handleCancelar(cita.id)} className="text-[11px] py-1.5">
                              <X className="h-3 w-3" />
                            </Boton>
                          </div>
                        ) : cita.estado === 'Cumplida' && cita.orden_id ? (
                          <div className="mt-2 text-[10px] text-faint">
                            Convertida en orden <a href={`/ordenes/${cita.orden_id}`} className="underline hover:text-foreground">#{cita.orden_id}</a>
                          </div>
                        ) : null}
                      </div>
                    )
                  })
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}