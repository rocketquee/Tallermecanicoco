/** Ficha 360 - Cliente y Vehículo (Bloque 6). */

import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  ArrowLeft,
  Calendar,
  Car,
  CircleAlert,
  ChevronRight,
  DollarSign,
  FileText,
  Mail,
  Phone,
  Wrench,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { formatearFechaCorta, formatearMoneda } from '../../lib/formato'
import { obtenerFicha360Cliente, obtenerFicha360Vehiculo } from '../../services/dashboard'
import type { Ficha360Cliente, Ficha360Vehiculo, EventoTimeline } from '../../types/dashboard'

const ICONOS_EVENTO: Record<string, LucideIcon> = {
  orden: FileText,
  pago: DollarSign,
  poliza: Calendar,
  recordatorio: CircleAlert,
  foto: Car,
  nota: Wrench,
}

const COLORES_EVENTO: Record<string, string> = {
  orden: 'bg-sky-500',
  pago: 'bg-emerald-500',
  poliza: 'bg-violet-500',
  recordatorio: 'bg-amber-500',
  foto: 'bg-pink-500',
  nota: 'bg-orange-500',
}

function EventoCard({ evento }: { evento: EventoTimeline }) {
  const Icono = ICONOS_EVENTO[evento.tipo] || CircleAlert
  const color = COLORES_EVENTO[evento.tipo] || 'bg-gray-500'

  return (
    <div className="flex items-start gap-3 p-3 rounded-panel border border-line bg-white/[0.02] hover:bg-white/[0.04] transition">
      <div className={`flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center ${color}`}>
        <Icono className="h-4 w-4 text-white" strokeWidth={2} />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <p className="text-[12px] font-medium truncate">{evento.titulo}</p>
          <span className="text-[10px] text-faint whitespace-nowrap">
            {formatearFechaCorta(evento.fecha.slice(0, 10))} {new Date(evento.fecha).toLocaleTimeString()}
          </span>
        </div>
        {evento.descripcion && (
          <p className="text-[11px] text-muted truncate">{evento.descripcion}</p>
        )}
        {evento.url && evento.orden_id && (
          <Link
            to={evento.url}
            className="mt-2 inline-flex items-center gap-1 text-[11px] text-sky-400 hover:underline"
          >
            Ver orden #{evento.orden_id.toString().padStart(4, '0')}
            <ChevronRight className="h-3 w-3" />
          </Link>
        )}
      </div>
    </div>
  )
}

function Ficha360ClienteView({ data }: { data: Ficha360Cliente }) {
  const esConfidencial = data.confidencial

  return (
    <div className="space-y-5">
      <Panel>
        <PanelCabecera
          titulo={esConfidencial ? 'Cliente confidencial' : data.nombre}
          descripcion={`Categoría: ${data.categoria} · Saldo: ${formatearMoneda(Number(data.saldo_total))}`}
          extra={
            <span className={`px-2.5 py-1 rounded-full text-[10px] font-medium tracking-wide uppercase ${
              data.categoria === 'VIP' ? 'bg-amber-500/20 text-amber-400 border-amber-500/30' : 'bg-sky-500/20 text-sky-400 border-sky-500/30'
            }`}>
              {data.categoria}
            </span>
          }
        />
        <div className="grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-4">
          {!esConfidencial && (
            <>
              <div className="flex items-center gap-3">
                <Phone className="h-5 w-5 text-muted" />
                <div>
                  <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Teléfono</p>
                  <p className="text-[13px] font-mono">{data.telefono ?? '—'}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Mail className="h-5 w-5 text-muted" />
                <div>
                  <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Correo</p>
                  <p className="text-[13px] truncate">{data.correo ?? '—'}</p>
                </div>
              </div>
            </>
          )}
          <div className="flex items-center gap-3">
            <DollarSign className="h-5 w-5 text-emerald-500" />
            <div>
              <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Saldo total</p>
              <p className="text-[15px] font-semibold tabular-nums text-emerald-500">
                {formatearMoneda(Number(data.saldo_total))}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <FileText className="h-5 w-5 text-sky-500" />
            <div>
              <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Órdenes</p>
              <p className="text-[15px] font-semibold tabular-nums">
                {data.ordenes_activas} activas / {data.ordenes_historicas} total
              </p>
            </div>
          </div>
        </div>
      </Panel>

      <Panel>
        <PanelCabecera
          titulo="Línea de tiempo"
          descripcion={`Historial completo: ${data.timeline.length} eventos`}
        />
        {data.timeline.length === 0 ? (
          <div className="text-center py-12 text-faint">
            <CircleAlert className="h-10 w-10 mx-auto mb-2 text-muted" />
            <p>Sin eventos registrados</p>
          </div>
        ) : (
          <div className="space-y-3 p-3">
            {data.timeline.map((evento, i) => (
              <EventoCard key={i} evento={evento} />
            ))}
          </div>
        )}
      </Panel>
    </div>
  )
}

function Ficha360VehiculoView({ data }: { data: Ficha360Vehiculo }) {
  return (
    <div className="space-y-5">
      <Panel>
        <PanelCabecera
          titulo={`${data.marca} ${data.modelo} ${data.anio}`}
          descripcion={`Placas: ${data.placas} · ${data.color ?? 'Sin color'} · VIN: ${data.vin ?? '—'}`}
          extra={
            <span className={`px-2.5 py-1 rounded-full text-[10px] font-medium tracking-wide uppercase ${
              data.poliza_vigente ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border-rose-500/30'
            }`}>
              {data.poliza_vigente ? 'Póliza vigente' : 'Póliza vencida/ausente'}
            </span>
          }
        />
        <div className="grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="flex items-center gap-3">
            <Car className="h-5 w-5 text-muted" />
            <div>
              <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Kilometraje</p>
              <p className="text-[13px] font-mono tabular-nums">
                {data.kilometraje_actual?.toLocaleString('es-MX') ?? '—'} km
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <DollarSign className="h-5 w-5 text-sky-500" />
            <div>
              <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Valor aprox.</p>
              <p className="text-[13px] font-semibold tabular-nums">
                {data.valor_aproximado ? formatearMoneda(Number(data.valor_aproximado)) : '—'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Wrench className="h-5 w-5 text-amber-500" />
            <div>
              <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Órdenes</p>
              <p className="text-[15px] font-semibold tabular-nums">
                {data.ordenes_activas} activas / {data.ordenes_historicas} total
              </p>
            </div>
          </div>
          {data.proximo_recordatorio && (
            <div className="flex items-center gap-3">
              <CircleAlert className="h-5 w-5 text-amber-500" />
              <div>
                <p className="text-[10px] font-medium tracking-wide uppercase text-faint">Próx. mantenimiento</p>
                <p className="text-[13px]">{data.proximo_recordatorio}</p>
              </div>
            </div>
          )}
        </div>
      </Panel>

      <Panel>
        <PanelCabecera
          titulo="Línea de tiempo del vehículo"
          descripcion={`Historial: ${data.timeline.length} eventos`}
        />
        {data.timeline.length === 0 ? (
          <div className="text-center py-12 text-faint">
            <CircleAlert className="h-10 w-10 mx-auto mb-2 text-muted" />
            <p>Sin eventos registrados</p>
          </div>
        ) : (
          <div className="space-y-3 p-3">
            {data.timeline.map((evento, i) => (
              <EventoCard key={i} evento={evento} />
            ))}
          </div>
        )}
      </Panel>
    </div>
  )
}

export function Ficha360() {
  const { tipo, id } = useParams<{ tipo: 'cliente' | 'vehiculo'; id: string }>()
  const entidadId = Number(id)
  const esCliente = tipo === 'cliente'

  const [data, setData] = useState<Ficha360Cliente | Ficha360Vehiculo | null>(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!Number.isInteger(entidadId) || entidadId <= 0) {
      setCargando(false)
      setError('ID inválido')
      return
    }

    setCargando(true)
    setError(null)

    const promesa = esCliente
      ? obtenerFicha360Cliente(entidadId)
      : obtenerFicha360Vehiculo(entidadId)

    promesa
      .then(setData)
      .catch(() => setError('No se pudo cargar la ficha 360'))
      .finally(() => setCargando(false))
  }, [entidadId, esCliente])

  if (cargando) {
    return (
      <div className="mx-auto w-full max-w-7xl space-y-5">
        <EncabezadoPagina
          etiqueta={esCliente ? 'Ficha 360 Cliente' : 'Ficha 360 Vehículo'}
          titulo={esCliente ? 'Ficha 360 Cliente' : 'Ficha 360 Vehículo'}
          descripcion="Cargando…"
        />
        <Panel className="h-64 animate-pulse">
          <div className="h-full" />
        </Panel>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-5 text-center">
        <CircleAlert className="h-12 w-12 mx-auto text-negative" />
        <p className="text-lg font-medium">No se pudo cargar la ficha</p>
        <Boton onClick={() => window.history.back()} className="mt-4">
          <ArrowLeft className="h-3.5 w-3.5" /> Regresar
        </Boton>
      </div>
    )
  }

  const dataCliente = data as Ficha360Cliente
  const dataVehiculo = data as Ficha360Vehiculo

  const descripcion = esCliente
    ? `Categoría: ${dataCliente.categoria} · Saldo: ${formatearMoneda(Number(dataCliente.saldo_total))}`
    : `Placas: ${dataVehiculo.placas} · ${dataVehiculo.marca} ${dataVehiculo.modelo}`

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta={esCliente ? 'Ficha 360 Cliente' : 'Ficha 360 Vehículo'}
        titulo={esCliente ? 'Ficha 360 Cliente' : 'Ficha 360 Vehículo'}
        descripcion={descripcion}
        acciones={
          <Link to={esCliente ? '/clientes' : '/vehiculos'} className={clasesBoton('secundario')}>
            <ArrowLeft className="h-3.5 w-3.5" />
            Regresar
          </Link>
        }
      />

      {esCliente ? (
        <Ficha360ClienteView data={data as Ficha360Cliente} />
      ) : (
        <Ficha360VehiculoView data={data as Ficha360Vehiculo} />
      )}
    </div>
  )
}