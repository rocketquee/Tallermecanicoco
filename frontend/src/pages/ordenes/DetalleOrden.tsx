import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  Ban,
  Camera,
  Car,
  CircleAlert,
  ClipboardList,
  EyeOff,
  FileText,
  Gauge,
  Hammer,
  LoaderCircle,
  Mail,
  MessageSquare,
  Pencil,
  Phone,
  Printer,
  RefreshCw,
  ShieldCheck,
  User,
  Wrench,
} from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { EtiquetaOrden } from '../../components/ui/EtiquetaOrden'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { useAuth } from '../../context/useAuth'
import { diasEntre, estadoPoliza, formatearFechaCorta, formatearMoneda } from '../../lib/formato'
import { etapasSiguientes, etiquetaEtapa } from '../../lib/ordenes-taller'
import { mensajeDeError } from '../../services/errores'
import { avanzarEtapa, obtenerOrden } from '../../services/ordenes'
import { obtenerSaldo } from '../../services/pagos'
import api from '../../services/api'
import { listarInspecciones, obtenerPlantilla } from '../../services/inspecciones'
import { listarDanos } from '../../services/danos'
import { listarTiempos, obtenerTiempoAbierto, detenerTiempo } from '../../services/tiempos'
import { listarNotas } from '../../services/notas'
import { listarHistorialOrden } from '../../services/auditoria'
import type { ClienteOrden, EstadoOrden, OrdenDetalle, VehiculoOrden } from '../../types/ordenes'
import type { Poliza } from '../../types/polizas'
import type { Inspeccion, PlantillaPunto } from '../../types/inspecciones'
import type { DanoVehiculo } from '../../types/danos'
import type { TiempoTrabajo, TiempoAbierto } from '../../types/tiempos'
import type { NotaOrden } from '../../types/notas'
import type { HistorialEtapa } from '../../types/auditoria'
import { CancelarOrdenModal } from './CancelarOrdenModal'
import { EditarOrdenModal } from './EditarOrdenModal'
import { GaleriaFotos } from '../../components/fotos/GaleriaFotos'
import { SubirFotos } from '../../components/fotos/SubirFotos'
import {
  InspeccionPanel,
  DanoPanel,
  NotaPanel,
  TiempoAbiertoPanel,
  TiemposListado,
} from './DetalleOrdenTabs'

const numeroOrden = (id: number) => `ORD-${String(id).padStart(4, '0')}`

function aNumero(valor: string | null): number | null {
  if (valor === null) {
    return null
  }
  const numero = Number(valor)
  return Number.isFinite(numero) ? numero : null
}

function fechaDe(iso: string): string {
  return formatearFechaCorta(iso.slice(0, 10))
}

function DatoFicha({
  icono,
  etiqueta,
  valor,
  mono = false,
}: {
  icono: ReactNode
  etiqueta: string
  valor: string
  mono?: boolean
}) {
  return (
    <div className="flex items-start gap-2.5">
      <span className="mt-0.5 shrink-0 text-faint">{icono}</span>
      <div className="min-w-0">
        <p className="text-[10px] font-medium tracking-[0.12em] text-faint uppercase">
          {etiqueta}
        </p>
        <p
          className={`mt-0.5 truncate text-[12px] text-foreground ${
            mono ? 'font-mono tracking-wide' : ''
          }`}
          title={valor}
        >
          {valor}
        </p>
      </div>
    </div>
  )
}

function TarjetaCliente({ cliente }: { cliente: ClienteOrden }) {
  return (
    <Panel className="h-full">
      <PanelCabecera
        titulo="Cliente"
        descripcion="Datos de contacto registrados en la ficha."
        extra={
          <span className="self-start rounded-full border border-line bg-white/[0.03] px-2.5 py-1 text-[10px] font-medium tracking-wide text-muted uppercase sm:self-auto">
            {cliente.categoria}
          </span>
        }
      />

      <div className="space-y-4 px-4 py-4 sm:px-5">
        <div className="flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-white/[0.04]">
            <User className="h-4 w-4 text-muted" strokeWidth={1.7} />
          </span>
          <div className="min-w-0">
            <p className="truncate text-[15px] font-semibold tracking-tight text-foreground">
              {cliente.nombre}
            </p>
            <p className="mt-0.5 text-[11px] text-faint">
              Cliente #{String(cliente.id).padStart(3, '0')}
              {cliente.confidencial ? ' · Ficha confidencial' : ''}
            </p>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <DatoFicha
            icono={<Phone className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="Teléfono"
            valor={cliente.telefono1 ?? 'Dato reservado'}
            mono
          />
          <DatoFicha
            icono={<Mail className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="Correo"
            valor={cliente.correo ?? 'Dato reservado'}
          />
          <DatoFicha
            icono={<FileText className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="RFC"
            valor={cliente.rfc ?? 'No registrado'}
            mono
          />
          <DatoFicha
            icono={<Wrench className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="Atención"
            valor={
              cliente.confidencial
                ? 'Identidad protegida'
                : 'Servicio general'
            }
          />
        </div>
      </div>
    </Panel>
  )
}

/** Resumen de la póliza de seguro del vehículo (VEH-04) con alerta de vencimiento a 30 días (VEH-05). */
function ResumenPoliza({ vehiculoId }: { vehiculoId: number }) {
  const [polizas, setPolizas] = useState<Poliza[] | null>(null)

  useEffect(() => {
    let vigente = true
    api
      .get<Poliza[]>(`/vehiculos/${vehiculoId}/polizas`)
      .then(({ data: datos }) => {
        if (vigente) setPolizas(datos)
      })
      .catch(() => {
        if (vigente) setPolizas([])
      })
    return () => {
      vigente = false
    }
  }, [vehiculoId])

  if (!polizas) {
    return null
  }

  const poliza = polizas.find((p) => p.activo) ?? polizas[0] ?? null
  if (!poliza) {
    return (
      <p className="text-[11px] leading-5 text-faint">
        Sin póliza de seguro registrada para esta unidad.
      </p>
    )
  }

  const hoyIso = new Date().toISOString().slice(0, 10)
  const estado = estadoPoliza(poliza.vigencia_fin, hoyIso)
  const dias = diasEntre(hoyIso, poliza.vigencia_fin)

  return (
    <div className="rounded-panel border border-line bg-white/[0.03] px-3.5 py-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-white/[0.05]">
          <ShieldCheck className="h-3.5 w-3.5 text-muted" strokeWidth={1.8} />
        </span>
        <p className="text-[11px] font-semibold text-foreground">Póliza de seguro</p>
        {estado === 'Por vencer' && (
          <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/40 bg-amber-400/10 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
            <CircleAlert className="h-3 w-3" />
            Vence en {dias} días
          </span>
        )}
        {estado === 'Vencida' && (
          <span className="inline-flex items-center gap-1 rounded-full border border-negative/40 bg-negative/10 px-2 py-0.5 text-[10px] font-semibold text-negative">
            <CircleAlert className="h-3 w-3" />
            Póliza vencida
          </span>
        )}
        {estado === 'Vigente' && (
          <span className="rounded-full border border-positive/30 bg-positive/10 px-2 py-0.5 text-[10px] font-semibold text-positive">
            Vigente
          </span>
        )}
      </div>
      <dl className="mt-2.5 grid gap-x-4 gap-y-1.5 text-[11px] sm:grid-cols-2">
        <div className="flex items-center justify-between gap-2">
          <dt className="text-faint">Aseguradora</dt>
          <dd className="truncate font-medium text-foreground">{poliza.aseguradora}</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="text-faint">Núm. póliza</dt>
          <dd className="font-mono text-foreground">{poliza.numero_poliza}</dd>
        </div>
        <div className="flex items-center justify-between gap-2 sm:col-span-2">
          <dt className="text-faint">Vigencia</dt>
          <dd className="text-foreground tabular-nums">
            {formatearFechaCorta(poliza.vigencia_inicio)} → {formatearFechaCorta(poliza.vigencia_fin)}
          </dd>
        </div>
        {poliza.cobertura && (
          <div className="sm:col-span-2">
            <dt className="text-faint">Cobertura</dt>
            <dd className="mt-0.5 leading-4 text-muted">{poliza.cobertura}</dd>
          </div>
        )}
      </dl>
    </div>
  )
}

function TarjetaVehiculo({ vehiculo }: { vehiculo: VehiculoOrden }) {
  return (
    <Panel className="h-full">
      <PanelCabecera
        titulo="Vehículo"
        descripcion="Unidad recibida en el taller."
        extra={
          <span className="self-start rounded-full border border-line bg-white/[0.03] px-2.5 py-1 text-[10px] font-medium tracking-wide text-muted uppercase sm:self-auto">
            {vehiculo.anio}
          </span>
        }
      />

      <div className="space-y-4 px-4 py-4 sm:px-5">
        <div className="flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-white/[0.04]">
            <Car className="h-4 w-4 text-muted" strokeWidth={1.7} />
          </span>
          <div className="min-w-0">
            <p className="font-mono text-[15px] font-semibold tracking-wider text-foreground">
              {vehiculo.placas}
            </p>
            <p className="mt-0.5 truncate text-[12px] text-muted">
              {vehiculo.marca} {vehiculo.modelo}
            </p>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <DatoFicha
            icono={<Car className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="Año / Color"
            valor={`${vehiculo.anio} · ${vehiculo.color ?? 'Sin color'}`}
          />
          <DatoFicha
            icono={<FileText className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="VIN"
            valor={vehiculo.vin ?? 'No registrado'}
            mono
          />
          <DatoFicha
            icono={<Gauge className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="Kilometraje de entrada"
            valor={
              vehiculo.kilometraje_entrada === null
                ? 'No registrado'
                : `${vehiculo.kilometraje_entrada.toLocaleString('es-MX')} km`
            }
            mono
          />
          <DatoFicha
            icono={<User className="h-3.5 w-3.5" strokeWidth={1.7} />}
            etiqueta="Propietario"
            valor={`Cliente #${String(vehiculo.id).padStart(3, '0')}`}
            mono
          />
        </div>

        <ResumenPoliza vehiculoId={vehiculo.id} />
      </div>
    </Panel>
  )
}

function PanelTotales({ orden }: { orden: OrdenDetalle }) {
  const piezas = aNumero(orden.total_piezas)
  const manoObra = aNumero(orden.total_mano_obra)
  const subtotal = aNumero(orden.subtotal)
  // El IVA llega del backend en orden.iva; si no viene, se calcula (16%).
  const iva = aNumero(orden.iva) ?? (subtotal !== null ? subtotal * 0.16 : null)
  const total = aNumero(orden.total)

  return (
    <Panel>
      <PanelCabecera
        titulo="Totales"
        descripcion="Subtotal, IVA y total de la orden."
      />

      {subtotal === null || iva === null || total === null ? (
        <div className="flex items-start gap-2.5 px-4 py-4 text-[11px] leading-5 text-faint sm:px-5">
          <EyeOff className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <p>
            Los importes no están disponibles para el rol Mecánico. Pide a
            recepción o al administrador el resumen de cobranza.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 px-4 py-4 sm:px-5 md:grid-cols-[minmax(0,1fr)_320px] md:items-start">
          <div className="text-[10px] leading-5 text-faint">
            <p className="font-medium tracking-[0.12em] uppercase">
              Resumen de cobranza
            </p>
            <p className="mt-1">
              Precios en pesos mexicanos. El IVA se calcula sobre el subtotal
              de servicios y refacciones.
            </p>
            <p className="mt-3">
              {orden.detalles.length}{' '}
              {orden.detalles.length === 1 ? 'concepto' : 'conceptos'} en esta
              orden.
            </p>
          </div>

          <dl className="space-y-2 text-[12px]">
            <div className="flex items-center justify-between gap-3">
              <dt className="text-muted">Refacciones</dt>
              <dd className="text-foreground tabular-nums">
                {formatearMoneda(piezas ?? 0)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="text-muted">Mano de obra</dt>
              <dd className="text-foreground tabular-nums">
                {formatearMoneda(manoObra ?? 0)}
              </dd>
            </div>
            <div className="my-1 border-t border-line" />
            <div className="flex items-center justify-between gap-3">
              <dt className="font-medium text-foreground">Subtotal</dt>
              <dd className="font-medium text-foreground tabular-nums">
                {formatearMoneda(subtotal)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="font-medium text-foreground">IVA (16%)</dt>
              <dd className="font-medium text-foreground tabular-nums">
                {formatearMoneda(iva)}
              </dd>
            </div>
            <div className="my-1 border-t border-line" />
            <div className="flex items-baseline justify-between gap-3">
              <dt className="text-[11px] font-medium tracking-[0.12em] text-faint uppercase">
                Total
              </dt>
              <dd className="text-[20px] font-semibold tracking-tight text-foreground tabular-nums">
                {formatearMoneda(total)}
              </dd>
            </div>
          </dl>
        </div>
      )}
    </Panel>
  )
}

function PanelDatosOrden({ orden }: { orden: OrdenDetalle }) {
  return (
    <Panel>
      <PanelCabecera titulo="Datos de la orden" />

      <dl className="space-y-3 px-4 py-4 text-[12px] sm:px-5">
        <div className="flex items-center justify-between gap-3">
          <dt className="text-muted">Etapa</dt>
          <dd>
            <EtiquetaOrden estado={orden.estado} />
          </dd>
        </div>
        <div className="flex items-center justify-between gap-3">
          <dt className="text-muted">Responsable</dt>
          <dd className="min-w-0 truncate text-foreground">
            {orden.mecanico_nombre ?? 'Sin asignar'}
          </dd>
        </div>
        {orden.mecanicos_participantes.length > 0 && (
          <div className="flex items-start justify-between gap-3">
            <dt className="text-muted">Equipo</dt>
            <dd className="max-w-56 text-right leading-5 text-foreground">
              {orden.mecanicos_participantes.map((mecanico) => mecanico.nombre).join(', ')}
            </dd>
          </div>
        )}
        <div className="flex items-center justify-between gap-3">
          <dt className="text-muted">Ingreso</dt>
          <dd className="text-foreground">{fechaDe(orden.created_at)}</dd>
        </div>
        <div className="flex items-center justify-between gap-3">
          <dt className="text-muted">Última actualización</dt>
          <dd className="text-foreground">{fechaDe(orden.updated_at)}</dd>
        </div>
        <div className="flex items-center justify-between gap-3 border-t border-line pt-3">
          <dt className="text-muted">Conceptos</dt>
          <dd className="text-foreground tabular-nums">
            {orden.detalles.length}
          </dd>
        </div>
        {orden.estado === 'Cancelado' && orden.motivo_cancelacion && (
          <div className="border-t border-negative/30 pt-3">
            <dt className="text-negative">Motivo de cancelación</dt>
            <dd className="mt-1 whitespace-pre-wrap leading-5 text-muted">
              {orden.motivo_cancelacion}
            </dd>
          </div>
        )}
      </dl>
    </Panel>
  )
}

function HojaImpresion({ orden }: { orden: OrdenDetalle }) {
  const subtotal = aNumero(orden.subtotal)
  // El IVA llega del backend en orden.iva; si no viene, se calcula (16%).
  const iva = aNumero(orden.iva) ?? (subtotal !== null ? subtotal * 0.16 : null)
  const total = aNumero(orden.total)
  const moneda = (valor: number | null) =>
    valor === null ? '—' : formatearMoneda(valor)

  return createPortal(
    <div id="orden-impresion" className="bg-white text-neutral-900">
      <header className="flex items-start justify-between gap-8 border-b-2 border-neutral-900 pb-4">
        <div>
          <p className="text-[18px] font-bold tracking-tight">
            APEX ELITE MOTORSPORT
          </p>
          <p className="mt-0.5 text-[9px] tracking-[0.18em] text-neutral-600 uppercase">
            Servicio automotriz de alto desempeño
          </p>
          <p className="mt-2 text-[10px] text-neutral-600">
            Sistema de gestión del taller
          </p>
        </div>
        <div className="text-right">
          <p className="text-[9px] tracking-[0.18em] text-neutral-600 uppercase">
            Orden de servicio
          </p>
          <p className="text-[22px] leading-tight font-bold tabular-nums">
            {numeroOrden(orden.id)}
          </p>
          <p className="text-[10px] text-neutral-600">
            {fechaDe(orden.created_at)} · {etiquetaEtapa(orden.estado)}
          </p>
        </div>
      </header>

      <section className="mt-5 grid grid-cols-2 gap-8 text-[10px]">
        <div>
          <p className="mb-1 text-[9px] font-semibold tracking-[0.14em] text-neutral-500 uppercase">
            Cliente
          </p>
          <p className="text-[12px] font-semibold">{orden.cliente.nombre}</p>
          <p className="mt-1 text-neutral-700">
            Tel. {orden.cliente.telefono1 ?? '—'}
          </p>
          <p className="text-neutral-700">
            Correo {orden.cliente.correo ?? '—'}
          </p>
          <p className="text-neutral-700">
            RFC {orden.cliente.rfc ?? '—'} · {orden.cliente.categoria}
          </p>
        </div>
        <div>
          <p className="mb-1 text-[9px] font-semibold tracking-[0.14em] text-neutral-500 uppercase">
            Vehículo
          </p>
          <p className="text-[12px] font-semibold">
            {orden.vehiculo.marca} {orden.vehiculo.modelo} {orden.vehiculo.anio}
          </p>
          <p className="mt-1 text-neutral-700">
            Placas {orden.vehiculo.placas} · Color{' '}
            {orden.vehiculo.color ?? '—'}
          </p>
          <p className="text-neutral-700">
            VIN {orden.vehiculo.vin ?? '—'}
          </p>
          <p className="text-neutral-700">
            Kilometraje{' '}
            {orden.vehiculo.kilometraje_entrada === null
              ? '—'
              : `${orden.vehiculo.kilometraje_entrada.toLocaleString('es-MX')} km`}
          </p>
        </div>
      </section>

      <p className="mt-4 text-[10px] text-neutral-700">
        <span className="font-semibold text-neutral-900">
          Trabajo reportado:
        </span>{' '}
        {orden.falla_reportada ?? 'Sin descripción registrada.'}
      </p>

      <table className="mt-4 w-full border-collapse text-[10px]">
        <thead>
          <tr className="border-y border-neutral-300 bg-neutral-100 text-left">
            <th className="py-1.5 pr-2 font-semibold">Concepto</th>
            <th className="px-2 py-1.5 text-right font-semibold">Cant.</th>
            <th className="px-2 py-1.5 text-right font-semibold">
              Precio unit.
            </th>
            <th className="py-1.5 pl-2 text-right font-semibold">Importe</th>
          </tr>
        </thead>
        <tbody>
          {orden.detalles.length === 0 ? (
            <tr>
              <td
                colSpan={4}
                className="py-3 text-center text-neutral-500"
              >
                Sin servicios ni refacciones registrados.
              </td>
            </tr>
          ) : (
            orden.detalles.map((linea) => (
              <tr key={linea.id} className="border-b border-neutral-200">
                <td className="py-1.5 pr-2">
                  <span className="mr-1.5 text-[8px] tracking-wide text-neutral-500 uppercase">
                    {linea.tipo === 'Servicio' ? 'Serv.' : 'Ref.'}
                  </span>
                  {linea.descripcion}
                </td>
                <td className="px-2 py-1.5 text-right tabular-nums">
                  {linea.cantidad}
                </td>
                <td className="px-2 py-1.5 text-right tabular-nums">
                  {moneda(aNumero(linea.precio_unitario))}
                </td>
                <td className="py-1.5 pl-2 text-right tabular-nums">
                  {moneda(aNumero(linea.importe))}
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>

      <div className="mt-3 flex justify-end">
        <table className="w-64 text-[10px]">
          <tbody>
            <tr>
              <td className="py-0.5 text-neutral-600">Subtotal</td>
              <td className="py-0.5 text-right tabular-nums">
                {moneda(subtotal)}
              </td>
            </tr>
            <tr>
              <td className="py-0.5 font-medium text-neutral-900">IVA (16%)</td>
              <td className="py-0.5 text-right font-medium text-neutral-900 tabular-nums">
                {moneda(iva)}
              </td>
            </tr>
            <tr className="border-t border-neutral-900">
              <td className="pt-1 text-[11px] font-semibold">Total</td>
              <td className="pt-1 text-right text-[13px] font-bold tabular-nums">
                {moneda(total)}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="mt-14 grid grid-cols-2 gap-10 text-center text-[9px] text-neutral-600">
        <div className="border-t border-neutral-400 pt-1">
          Firma del cliente
        </div>
        <div className="border-t border-neutral-400 pt-1">
          Recibido por el taller
        </div>
      </div>

      <p className="mt-6 text-center text-[8px] text-neutral-500">
        Documento generado por Apex Elite Motorsport · {numeroOrden(orden.id)} ·{' '}
        {fechaDe(orden.created_at)}
      </p>
    </div>,
    document.body,
  )
}

function EsqueletoDetalle() {
  return (
    <div className="animate-pulse space-y-5">
      <div className="h-24 rounded-panel border border-line bg-panel" />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_360px]">
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="h-56 rounded-panel border border-line bg-panel" />
            <div className="h-56 rounded-panel border border-line bg-panel" />
          </div>
          <div className="h-72 rounded-panel border border-line bg-panel" />
        </div>
        <div className="space-y-5">
          <div className="h-80 rounded-panel border border-line bg-panel" />
          <div className="h-44 rounded-panel border border-line bg-panel" />
        </div>
      </div>
    </div>
  )
}

type TabDetalle = 'resumen' | 'inspeccion' | 'danos' | 'fotos' | 'notas' | 'tiempo' | 'historial';

export function DetalleOrden() {
  const { usuario } = useAuth()
  const navegar = useNavigate()
  const { id } = useParams<{ id: string }>()
  const ordenId = Number(id)
  const idValido = Number.isInteger(ordenId) && ordenId > 0

  const [orden, setOrden] = useState<OrdenDetalle | null>(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [recarga, setRecarga] = useState(0)
  const [avanzando, setAvanzando] = useState(false)
  const [mensajeAccion, setMensajeAccion] = useState<string | null>(null)
  const [errorAccion, setErrorAccion] = useState<string | null>(null)
  // Confirmación de cierre de orden cuando hay saldo pendiente (Listo -> Entregado)
  const [confirmandoEntrega, setConfirmandoEntrega] = useState(false)
  const [saldoPendiente, setSaldoPendiente] = useState<number | null>(null)
  const [mostrarCancelacion, setMostrarCancelacion] = useState(false)
  const [mostrarEdicion, setMostrarEdicion] = useState(false)
  const [mostrarSubirFotos, setMostrarSubirFotos] = useState(false)
  const [recargaFotos, setRecargaFotos] = useState(0)

  // Tabs
  const [tabActiva, setTabActiva] = useState<TabDetalle>('resumen')

  // Datos de tabs
  const [inspecciones, setInspecciones] = useState<Inspeccion[]>([])
  const [cargandoInspecciones, setCargandoInspecciones] = useState(false)
  const [plantillaRecepcion, setPlantillaRecepcion] = useState<PlantillaPunto[]>([])
  const [plantillaMultipunto, setPlantillaMultipunto] = useState<PlantillaPunto[]>([])

  const [danos, setDanos] = useState<DanoVehiculo[]>([])
  const [cargandoDanos, setCargandoDanos] = useState(false)

  const [tiempos, setTiempos] = useState<TiempoTrabajo[]>([])
  const [cargandoTiempos, setCargandoTiempos] = useState(false)
  const [tiempoAbierto, setTiempoAbierto] = useState<TiempoAbierto | null>(null)

  const [notas, setNotas] = useState<NotaOrden[]>([])
  const [cargandoNotas, setCargandoNotas] = useState(false)
  const [historial, setHistorial] = useState<HistorialEtapa[]>([])
  const [cargandoHistorial, setCargandoHistorial] = useState(false)

  // Cargar orden principal
  useEffect(() => {
    if (!idValido) {
      setCargando(false)
      setError('El identificador de la orden no es válido.')
      return
    }

    let vigente = true
    setCargando(true)
    setError(null)

    obtenerOrden(ordenId)
      .then((datos) => {
        if (vigente) {
          setOrden(datos)
        }
      })
      .catch((fallo: unknown) => {
        if (!vigente) {
          return
        }
        setOrden(null)
        setError(mensajeDeError(fallo, 'No se pudo cargar la orden.'))
      })
      .finally(() => {
        if (vigente) {
          setCargando(false)
        }
      })

    return () => {
      vigente = false
    }
  }, [ordenId, idValido, recarga])

  // Cargar datos de tabs cuando cambia la orden o recarga
  useEffect(() => {
    if (!orden) return

    let vigente = true

    // Inspecciones
    const cargarInspecciones = async () => {
      setCargandoInspecciones(true)
      try {
        const [insps, plantRecepcion, plantMultipunto] = await Promise.all([
          listarInspecciones(ordenId),
          obtenerPlantilla(ordenId, 'Recepcion'),
          obtenerPlantilla(ordenId, 'Multipunto'),
        ])
        if (vigente) {
          setInspecciones(insps)
          setPlantillaRecepcion(plantRecepcion)
          setPlantillaMultipunto(plantMultipunto)
        }
      } catch {
        if (vigente) {
          setInspecciones([])
          setPlantillaRecepcion([])
          setPlantillaMultipunto([])
        }
      } finally {
        if (vigente) setCargandoInspecciones(false)
      }
    }

    // Daños
    const cargarDanos = async () => {
      setCargandoDanos(true)
      try {
        const datos = await listarDanos(ordenId)
        if (vigente) setDanos(datos)
      } catch {
        if (vigente) setDanos([])
      } finally {
        if (vigente) setCargandoDanos(false)
      }
    }

    // Tiempos
    const cargarTiempos = async () => {
      setCargandoTiempos(true)
      try {
        const [t, abierto] = await Promise.all([
          listarTiempos(ordenId),
          obtenerTiempoAbierto().catch(() => null),
        ])
        if (vigente) {
          setTiempos(t)
          setTiempoAbierto(abierto)
        }
      } catch {
        if (vigente) {
          setTiempos([])
          setTiempoAbierto(null)
        }
      } finally {
        if (vigente) setCargandoTiempos(false)
      }
    }

    // Notas
    const cargarNotas = async () => {
      setCargandoNotas(true)
      try {
        const datos = await listarNotas(ordenId)
        if (vigente) setNotas(datos)
      } catch {
        if (vigente) setNotas([])
      } finally {
        if (vigente) setCargandoNotas(false)
      }
    }

    const cargarHistorial = async () => {
      setCargandoHistorial(true)
      try {
        const datos = await listarHistorialOrden(ordenId)
        if (vigente) setHistorial(datos)
      } catch {
        if (vigente) setHistorial([])
      } finally {
        if (vigente) setCargandoHistorial(false)
      }
    }

    // Cargar todo en paralelo
    Promise.all([cargarInspecciones(), cargarDanos(), cargarTiempos(), cargarNotas(), cargarHistorial()])

    return () => {
      vigente = false
    }
  }, [orden, recarga, ordenId])

  const totalConceptos = orden
    ? new Set(orden.detalles.map((linea) => linea.tipo)).size
    : 0

  if (cargando) {
    return (
      <div className="mx-auto w-full max-w-7xl space-y-5">
        <EncabezadoPagina
          etiqueta="Orden de servicio"
          titulo={`ORD-${String(ordenId).padStart(4, '0')}`}
          descripcion="Cargando el detalle de la orden…"
        />
        <EsqueletoDetalle />
      </div>
    )
  }

  if (error || !orden) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-5">
        <EncabezadoPagina
          etiqueta="Orden de servicio"
          titulo="Detalle de orden"
          descripcion="No pudimos mostrar esta orden."
          acciones={
            <Link to="/ordenes" className={clasesBoton('secundario')}>
              <ArrowLeft className="h-3.5 w-3.5" />
              Regresar
            </Link>
          }
        />
        <Panel className="px-5 py-8 text-center">
          <span className="mx-auto flex h-11 w-11 items-center justify-center rounded-full border border-negative/30 bg-negative/10 text-negative">
            <CircleAlert className="h-5 w-5" strokeWidth={1.8} />
          </span>
          <p className="mt-4 text-[13px] font-medium text-foreground">
            {error ?? 'La orden no existe o no tienes acceso a ella.'}
          </p>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
            <Boton
              variante="secundario"
              onClick={() => setRecarga((valor) => valor + 1)}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Reintentar
            </Boton>
            <Link to="/ordenes" className={clasesBoton('primario')}>
              Ir a órdenes
            </Link>
          </div>
        </Panel>
      </div>
    )
  }

  // "Listo" no está en ETAPAS_FLUJO (el cierre es un flujo aparte): el
  // destino "Entregado" se calcula aquí para el botón de cerrar y facturar.
  const siguiente: EstadoOrden | null =
    orden.estado === 'Listo'
      ? 'Entregado'
      : (etapasSiguientes(orden.estado)[0] ?? null)
  // El cierre de orden (Listo -> Entregado) es exclusivo del Administrador;
  // el Mecánico solo avanza dentro del flujo de taller.
  const puedeAvanzar =
    orden.activo &&
    (usuario?.rol === 'Administrador' ||
      (usuario?.rol === 'Mecanico' && orden.estado !== 'Listo'))
  const puedeEditar =
    orden.activo &&
    usuario?.rol === 'Administrador' &&
    orden.estado !== 'Entregado' &&
    orden.estado !== 'Cancelado'
  const puedeCancelar =
    orden.activo &&
    usuario?.rol === 'Administrador' &&
    orden.estado !== 'Entregado' &&
    orden.estado !== 'Cancelado'

  async function alAvanzarEtapa() {
    if (!orden || !siguiente) {
      return
    }

    // Cierre de orden (Listo -> Entregado): se valida primero el saldo. Con
    // saldo 0 se entrega la orden y se redirige a Facturación con la orden
    // precargada; con saldo pendiente se pregunta si se solicita autorización
    // o se cancela la operación.
    if (siguiente === 'Entregado') {
      setAvanzando(true)
      setMensajeAccion(null)
      setErrorAccion(null)
      try {
        const saldo = await obtenerSaldo(orden.id)
        const pendiente = aNumero(saldo.saldo) ?? 0
        if (pendiente > 0) {
          setSaldoPendiente(pendiente)
          setConfirmandoEntrega(true)
          return
        }
        await avanzarEtapa(orden.id)
        // Se recarga el detalle para traer los totales recalculados por el
        // backend (piezas + mano de obra + IVA) sin mostrar el esqueleto.
        const detalle = await obtenerOrden(orden.id)
        setOrden(detalle)
        navegar(`/facturacion?orden_id=${orden.id}`, {
          state: { ordenId: orden.id },
        })
      } catch (fallo) {
        setErrorAccion(
          mensajeDeError(fallo, 'No se pudo cerrar la orden.'),
        )
      } finally {
        setAvanzando(false)
      }
      return
    }

    setAvanzando(true)
    setMensajeAccion(null)
    setErrorAccion(null)
    try {
      await avanzarEtapa(orden.id)
      // Se recarga el detalle para traer los totales recalculados por el
      // backend (piezas + mano de obra + IVA) sin mostrar el esqueleto.
      const detalle = await obtenerOrden(orden.id)
      setOrden(detalle)
      setMensajeAccion(
        `La orden avanzó a ${etiquetaEtapa(detalle.estado)}.`,
      )
    } catch (fallo) {
      setErrorAccion(
        mensajeDeError(fallo, 'No se pudo avanzar la etapa de la orden.'),
      )
    } finally {
      setAvanzando(false)
    }
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Orden de servicio"
        titulo={numeroOrden(orden.id)}
        descripcion={`${orden.cliente.nombre} · ${orden.vehiculo.marca} ${orden.vehiculo.modelo} ${orden.vehiculo.anio} · ${orden.vehiculo.placas}`}
        acciones={
          <>
            <Link to="/ordenes" className={clasesBoton('secundario')}>
              <ArrowLeft className="h-3.5 w-3.5" />
              Regresar
            </Link>
            <Boton
              variante="secundario"
              onClick={() => setRecarga((valor) => valor + 1)}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Actualizar
            </Boton>
            {puedeAvanzar && siguiente && (
              <Boton
                onClick={alAvanzarEtapa}
                disabled={avanzando}
                className="px-5 py-3 text-[13px] font-bold shadow-[0_16px_32px_-16px_rgba(245,158,11,0.5)] hover:-translate-y-0.5"
              >
                {avanzando ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <ArrowRight className="h-4 w-4" strokeWidth={2.5} />
                )}
                {avanzando
                  ? 'Avanzando…'
                  : siguiente === 'Entregado'
                    ? 'Cerrar orden y facturar'
                    : `Avanzar a ${etiquetaEtapa(siguiente)}`}
              </Boton>
            )}
            {puedeEditar && (
              <Boton variante="secundario" onClick={() => setMostrarEdicion(true)}>
                <Pencil className="h-3.5 w-3.5" />
                Editar / Mecánicos
              </Boton>
            )}
            {puedeCancelar && (
              <Boton variante="peligro" onClick={() => setMostrarCancelacion(true)}>
                <Ban className="h-3.5 w-3.5" />
                Cancelar orden
              </Boton>
            )}
            <Boton onClick={() => window.print()}>
              <Printer className="h-3.5 w-3.5" />
              Imprimir Orden
            </Boton>
          </>
        }
      />

      {mensajeAccion && (
        <div
          role="status"
          className="flex items-start justify-between gap-4 rounded-panel border border-positive/30 bg-positive/10 px-4 py-3.5 text-[12px] leading-5 text-foreground"
        >
          <p>{mensajeAccion}</p>
          <button
            type="button"
            onClick={() => setMensajeAccion(null)}
            aria-label="Cerrar aviso"
            className="rounded-md px-1.5 text-lg leading-none text-positive/70 transition hover:text-positive"
          >
            ×
          </button>
        </div>
      )}

      {errorAccion && (
        <div
          role="alert"
          className="flex items-start justify-between gap-4 rounded-panel border border-negative/30 bg-negative/10 px-4 py-3.5 text-[12px] leading-5 text-negative"
        >
          <p>{errorAccion}</p>
          <button
            type="button"
            onClick={() => setErrorAccion(null)}
            aria-label="Cerrar error"
            className="rounded-md px-1.5 text-lg leading-none text-negative/70 transition hover:text-negative"
          >
            ×
          </button>
        </div>
      )}

      {confirmandoEntrega && saldoPendiente !== null && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-panel border border-amber-400/30 bg-amber-400/10 px-4 py-3.5 text-[12px] leading-5 text-foreground sm:flex-row sm:items-center sm:justify-between"
        >
          <p>
            La orden {numeroOrden(orden.id)} tiene saldo pendiente de{' '}
            <span className="font-semibold text-amber-300 tabular-nums">
              {formatearMoneda(saldoPendiente)}
            </span>
            . ¿Deseas solicitar autorización para entregar con saldo o
            cancelar la operación?
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <Boton
              onClick={() =>
                navegar('/autorizaciones', {
                  state: { ordenId: orden.id, tipo: 'Saldo_Pendiente' },
                })
              }
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              Solicitar autorización
            </Boton>
            <Boton
              variante="secundario"
              onClick={() => {
                setConfirmandoEntrega(false)
                setSaldoPendiente(null)
              }}
            >
              Cancelar
            </Boton>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <EtiquetaOrden estado={orden.estado} />
        <span className="rounded-full border border-line bg-white/[0.03] px-2.5 py-1 text-[11px] font-medium text-muted">
          Ingreso {fechaDe(orden.created_at)}
        </span>
        <span className="rounded-full border border-line bg-white/[0.03] px-2.5 py-1 text-[11px] font-medium text-muted">
          Responsable: {orden.mecanico_nombre ?? 'Sin asignar'}
        </span>
        {tiempoAbierto && (
          <button
            type="button"
            onClick={() => setTabActiva('tiempo')}
            title="Ir al cronómetro de trabajo"
            className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/40 bg-amber-400/10 px-2.5 py-1 text-[11px] font-semibold text-amber-300 shadow-[0_0_16px_rgba(245,158,11,0.35)] transition hover:bg-amber-400/20"
          >
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-amber-400" />
            Cronómetro activo
          </button>
        )}
        {!orden.activo && (
          <span className="rounded-full border border-negative/30 bg-negative/10 px-2.5 py-1 text-[11px] font-medium text-negative">
            Orden dada de baja
          </span>
        )}
      </div>

      {/* Navegación de tabs */}
      <div className="border-b border-line">
        <nav className="flex gap-1 overflow-x-auto px-4" role="tablist" aria-label="Secciones del detalle de la orden">
          {[
            { id: 'resumen', label: 'Resumen', icon: <FileText className="h-3.5 w-3.5" /> },
            { id: 'inspeccion', label: 'Inspección', icon: <ClipboardList className="h-3.5 w-3.5" /> },
            { id: 'danos', label: 'Daños', icon: <Hammer className="h-3.5 w-3.5" /> },
            { id: 'fotos', label: 'Fotos', icon: <FileText className="h-3.5 w-3.5" /> },
            { id: 'notas', label: 'Notas', icon: <MessageSquare className="h-3.5 w-3.5" /> },
            { id: 'tiempo', label: 'Tiempo', icon: <Gauge className="h-3.5 w-3.5" /> },
            { id: 'historial', label: 'Historial', icon: <ClipboardList className="h-3.5 w-3.5" /> },
          ].map((tab) => (
            <button
              key={tab.id}
              role="tab"
              aria-selected={tabActiva === tab.id}
              aria-controls={`panel-${tab.id}`}
              id={`tab-${tab.id}`}
              onClick={() => setTabActiva(tab.id as TabDetalle)}
              className={`flex items-center gap-1.5 px-3 py-2.5 text-[11px] font-medium transition rounded-t-panel border-b-2 -mb-px whitespace-nowrap ${
                tabActiva === tab.id
                  ? 'border-amber-500 text-amber-400 bg-amber-500/10'
                  : 'text-faint hover:text-foreground hover:bg-white/[0.02] border-transparent'
              }`}
            >
              <span className="flex h-5 w-5 items-center justify-center">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Contenido de tabs */}
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_360px]">
        {tabActiva === 'resumen' && (
          <>
            <div className="min-w-0 space-y-5" role="tabpanel" id="panel-resumen" aria-labelledby="tab-resumen">
              <section className="grid gap-4 sm:grid-cols-2">
                <TarjetaCliente cliente={orden.cliente} />
                <TarjetaVehiculo vehiculo={orden.vehiculo} />
              </section>

          <Panel>
            <PanelCabecera
              titulo="Falla reportada"
              descripcion="Motivo de ingreso descrito por el cliente al dejar la unidad."
              extra={
                <span className="self-start rounded-full border border-line bg-white/[0.03] px-2.5 py-1 text-[10px] font-medium tracking-wide text-faint uppercase sm:self-auto">
                  Recepción
                </span>
              }
            />
            <p className="border-l-2 border-line-strong px-4 py-4 text-[12px] leading-6 text-muted sm:px-5">
              {orden.falla_reportada ?? (
                <span className="text-faint">Sin descripción registrada.</span>
              )}
            </p>
          </Panel>

          <Panel>
            <PanelCabecera
              titulo="Diagnóstico del mecánico"
              descripcion="Hallazgos y notas registradas durante el trabajo."
              extra={
                <span className="self-start rounded-full border border-violet-400/30 bg-violet-400/10 px-2.5 py-1 text-[10px] font-medium tracking-wide text-violet-300 uppercase sm:self-auto">
                  Taller
                </span>
              }
            />
            <p className="border-l-2 border-violet-400/30 px-4 py-4 text-[12px] leading-6 text-muted sm:px-5">
              {orden.diagnostico ?? (
                <span className="text-faint">
                  Aún no hay diagnóstico registrado.
                </span>
              )}
            </p>
          </Panel>

          <Panel>
            <PanelCabecera
              titulo="Servicios y refacciones"
              descripcion="Conceptos cargados a la orden con su cantidad y precio."
              extra={
                <span className="self-start rounded-full border border-line bg-white/[0.03] px-2.5 py-1 text-[11px] font-medium text-muted tabular-nums sm:self-auto">
                  {orden.detalles.length} conceptos
                </span>
              }
            />

            <div className="overflow-x-auto">
              <table className="w-full min-w-[620px] text-left text-[13px]">
                <thead className="bg-white/[0.02] text-[10px] tracking-[0.14em] text-faint uppercase">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-medium sm:px-5">
                      Concepto
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-right font-medium"
                    >
                      Cant.
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-right font-medium"
                    >
                      Precio unit.
                    </th>
                    <th
                      scope="col"
                      className="px-4 py-3 text-right font-medium sm:px-5"
                    >
                      Importe
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {orden.detalles.length === 0 ? (
                    <tr>
                      <td
                        colSpan={4}
                        className="px-4 py-10 text-center text-[12px] text-faint sm:px-5"
                      >
                        Aún no hay servicios ni refacciones cargados en esta
                        orden.
                      </td>
                    </tr>
                  ) : (
                    orden.detalles.map((linea) => {
                      const precio = aNumero(linea.precio_unitario)
                      const importe = aNumero(linea.importe)

                      return (
                        <tr
                          key={linea.id}
                          className="transition hover:bg-white/[0.025]"
                        >
                          <td className="px-4 py-4 sm:px-5">
                            <div className="flex items-start gap-2.5">
                              <span
                                className={`mt-0.5 inline-flex shrink-0 rounded-md border px-1.5 py-0.5 text-[9px] font-semibold tracking-wide uppercase ${
                                  linea.tipo === 'Servicio'
                                    ? 'border-slate-500/40 bg-slate-500/10 text-slate-300'
                                    : 'border-amber-400/30 bg-amber-400/10 text-amber-300'
                                }`}
                              >
                                {linea.tipo === 'Servicio' ? 'Serv.' : 'Ref.'}
                              </span>
                              <p className="text-[13px] font-medium text-foreground">
                                {linea.descripcion}
                              </p>
                            </div>
                          </td>
                          <td className="px-4 py-4 text-right text-muted tabular-nums">
                            {linea.cantidad}
                          </td>
                          <td className="px-4 py-4 text-right tabular-nums">
                            {precio === null ? (
                              <span className="inline-flex items-center gap-1.5 text-[11px] text-faint">
                                <EyeOff className="h-3.5 w-3.5" />
                                No visible
                              </span>
                            ) : (
                              <span className="text-muted">
                                {formatearMoneda(precio)}
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-4 text-right font-medium text-foreground tabular-nums sm:px-5">
                            {importe === null ? (
                              <span className="text-[11px] font-normal text-faint">
                                No visible
                              </span>
                            ) : (
                              formatearMoneda(importe)
                            )}
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>

            <p className="border-t border-line px-4 py-3 text-[11px] text-faint sm:px-5">
              {totalConceptos > 0
                ? 'Los importes se calculan con el precio pactado al momento de cargar el concepto.'
                : 'Las refacciones se agregan cuando el mecánico registra su avance desde esta misma orden.'}
            </p>
          </Panel>

          <PanelTotales orden={orden} />
        </div>

        <aside className="min-w-0 space-y-5">
          <PanelDatosOrden orden={orden} />
        </aside>
      </>
      )}

      {/* Tab: Inspección */}
      {tabActiva === 'inspeccion' && (
        <div role="tabpanel" id="panel-inspeccion" aria-labelledby="tab-inspeccion" className="lg:col-span-2 space-y-5">
          <Panel>
            <PanelCabecera
              titulo="Inspecciones"
              descripcion="Inspección de Recepción y Multipunto. Los puntos en Urgente generan recomendaciones para el Administrador."
            />
            {cargandoInspecciones ? (
              <div className="flex items-center justify-center py-8">
                <LoaderCircle className="h-6 w-6 animate-spin text-muted" />
              </div>
            ) : inspecciones.length === 0 ? (
              <div className="text-center py-8 text-faint">
                <ClipboardList className="h-10 w-10 mx-auto mb-2 text-muted" />
                <p>No hay inspecciones registradas.</p>
              </div>
            ) : (
              <div className="space-y-5">
                {inspecciones.map((insp) => (
                  <InspeccionPanel
                    key={insp.id}
                    inspeccion={insp}
                    plantilla={insp.tipo === 'Recepcion' ? plantillaRecepcion : plantillaMultipunto}
                    usuario={usuario!}
                  />
                ))}
              </div>
            )}
          </Panel>
        </div>
      )}

      {/* Tab: Daños */}
      {tabActiva === 'danos' && (
        <div role="tabpanel" id="panel-danos" aria-labelledby="tab-danos" className="lg:col-span-2 space-y-5">
          <Panel>
            <PanelCabecera
              titulo="Daños del vehículo"
              descripcion="Daños previos (al recibir) y detectados en taller. Cada daño puede tener foto de evidencia."
            />
            {cargandoDanos ? (
              <div className="flex items-center justify-center py-8">
                <LoaderCircle className="h-6 w-6 animate-spin text-muted" />
              </div>
            ) : danos.length === 0 ? (
              <div className="text-center py-8 text-faint">
                <Hammer className="h-10 w-10 mx-auto mb-2 text-muted" />
                <p>No hay daños registrados.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {danos.map((dano) => (
                  <DanoPanel key={dano.id} dano={dano} />
                ))}
              </div>
            )}
          </Panel>
        </div>
      )}

      {/* Tab: Fotos */}
      {tabActiva === 'fotos' && (
        <div role="tabpanel" id="panel-fotos" aria-labelledby="tab-fotos" className="lg:col-span-2">
          <div className="space-y-5">
            {orden.activo && (
              <Panel>
                <PanelCabecera
                  titulo="Evidencia fotográfica"
                  descripcion="Captura fotos de ingreso, proceso y entrega; máximo 30 por orden."
                  extra={
                    <Boton variante="secundario" onClick={() => setMostrarSubirFotos((valor) => !valor)}>
                      <Camera className="h-3.5 w-3.5" />
                      {mostrarSubirFotos ? 'Ocultar carga' : 'Subir fotos'}
                    </Boton>
                  }
                />
                {mostrarSubirFotos && (
                  <div className="px-5 pb-5">
                    <SubirFotos
                      ordenId={orden.id}
                      onCompletado={() => {
                        setMostrarSubirFotos(false)
                        setRecargaFotos((valor) => valor + 1)
                        setMensajeAccion('Fotos registradas correctamente.')
                      }}
                      onCerrar={() => setMostrarSubirFotos(false)}
                    />
                  </div>
                )}
              </Panel>
            )}
            <GaleriaFotos key={recargaFotos} ordenId={orden.id} />
          </div>
        </div>
      )}

      {/* Tab: Notas */}
      {tabActiva === 'notas' && (
        <div role="tabpanel" id="panel-notas" aria-labelledby="tab-notas" className="lg:col-span-2 space-y-5">
          <Panel>
            <PanelCabecera
              titulo="Notas internas"
              descripcion="Comunicación entre mecánico, recepción y administración. Visibilidad: Taller o Administración."
            />
            {cargandoNotas ? (
              <div className="flex items-center justify-center py-8">
                <LoaderCircle className="h-6 w-6 animate-spin text-muted" />
              </div>
            ) : notas.length === 0 ? (
              <div className="text-center py-8 text-faint">
                <MessageSquare className="h-10 w-10 mx-auto mb-2 text-muted" />
                <p>No hay notas internas.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {notas.map((nota) => (
                  <NotaPanel key={nota.id} nota={nota} />
                ))}
              </div>
            )}
          </Panel>
        </div>
      )}

      {/* Tab: Tiempo */}
      {tabActiva === 'tiempo' && (
        <div role="tabpanel" id="panel-tiempo" aria-labelledby="tab-tiempo" className="lg:col-span-2 space-y-5">
          <Panel
            className={
              tiempoAbierto
                ? 'border-amber-400/40 shadow-[0_0_40px_-12px_rgba(245,158,11,0.45)]'
                : undefined
            }
          >
            <PanelCabecera
              titulo="Cronómetro de trabajo"
              descripcion="Registro de horas reales por tarea. Un solo cronómetro abierto por mecánico."
              extra={
                tiempoAbierto ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/40 bg-amber-400/10 px-2.5 py-1 text-[10px] font-semibold tracking-[0.08em] text-amber-300 uppercase shadow-[0_0_14px_rgba(245,158,11,0.35)]">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-amber-400" />
                    En curso
                  </span>
                ) : undefined
              }
            />
            {cargandoTiempos ? (
              <div className="flex items-center justify-center py-8">
                <LoaderCircle className="h-6 w-6 animate-spin text-muted" />
              </div>
            ) : (
              <>
                {tiempoAbierto && (
                  <div className="mx-4 mt-4 rounded-panel ring-1 ring-amber-400/40 shadow-[0_0_36px_-8px_rgba(245,158,11,0.45)] sm:mx-5">
                    <TiempoAbiertoPanel
                      tiempo={tiempoAbierto}
                      onDetener={async () => {
                        try {
                          await detenerTiempo()
                          setRecarga((v) => v + 1)
                        } catch (e) {
                          console.error(e)
                        }
                      }}
                    />
                  </div>
                )}
                <TiemposListado tiempos={tiempos} />
              </>
            )}
          </Panel>
        </div>
      )}

      {tabActiva === 'historial' && (
        <div role="tabpanel" id="panel-historial" aria-labelledby="tab-historial" className="lg:col-span-2">
          <Panel>
            <PanelCabecera titulo="Historial de etapas" descripcion="Registro inmutable de cada cambio, con usuario y fecha." />
            {cargandoHistorial ? (
              <div className="flex justify-center py-8"><LoaderCircle className="h-6 w-6 animate-spin text-muted" /></div>
            ) : historial.length === 0 ? (
              <p className="py-8 text-center text-faint">No hay historial registrado.</p>
            ) : (
              <ol className="space-y-0 px-5 py-4">
                {historial.map((etapa) => (
                  <li key={etapa.id} className="relative border-l border-line pb-5 pl-5 last:pb-0">
                    <span className="absolute -left-1.5 top-1 h-3 w-3 rounded-full bg-amber-500" />
                    <p className="text-[12px] font-medium">
                      {etapa.etapa_anterior ? `${etapa.etapa_anterior} → ` : 'Apertura → '}
                      <strong>{etapa.etapa_nueva}</strong>
                    </p>
                    <p className="mt-1 text-[11px] text-faint">
                      {etapa.usuario_nombre} · {new Date(etapa.created_at).toLocaleString()}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </Panel>
        </div>
      )}

      </div>
      {/* Fin grid container */}

      {mostrarEdicion && (
        <EditarOrdenModal
          orden={orden}
          onCerrar={() => setMostrarEdicion(false)}
          onGuardada={(actualizada) => {
            setOrden(actualizada)
            setMostrarEdicion(false)
            setErrorAccion(null)
            setMensajeAccion('Falla y equipo de mecánicos actualizados.')
          }}
        />
      )}

      {mostrarCancelacion && (
        <CancelarOrdenModal
          ordenId={orden.id}
          onCerrar={() => setMostrarCancelacion(false)}
          onCancelada={() => {
            setMostrarCancelacion(false)
            setErrorAccion(null)
            setMensajeAccion(
              `La orden ${numeroOrden(orden.id)} fue cancelada. El motivo quedó registrado en la bitácora.`,
            )
            setRecarga((valor) => valor + 1)
          }}
        />
      )}

      <HojaImpresion orden={orden} />
    </div>
  )
}
