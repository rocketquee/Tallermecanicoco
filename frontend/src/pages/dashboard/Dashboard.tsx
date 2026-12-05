import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { format, startOfMonth, subMonths } from 'date-fns'
import { es } from 'date-fns/locale'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  AlertTriangle,
  ArrowRight,
  CarFront,
  CheckCircle2,
  ClipboardList,
  Crown,
  Inbox,
  PackageX,
  Plus,
  RefreshCw,
  ShieldCheck,
  Users,
  Wrench,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { DashboardHeader } from '../../components/dashboard/DashboardHeader'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EtiquetaOrden } from '../../components/ui/EtiquetaOrden'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { useAuth } from '../../context/useAuth'
import { diasEntre, formatearFechaCorta, formatearMoneda } from '../../lib/formato'
import { listarClientes } from '../../services/clientes'
import { listarRefacciones } from '../../services/refacciones'
import { listarOrdenes } from '../../services/ordenes'
import { listarVehiculos } from '../../services/vehiculos'
import type { Cliente } from '../../types/clientes'
import type { RefaccionDisponible } from '../../types/inventario'
import type { EstadoOrden, Orden } from '../../types/ordenes'
import type { Vehiculo } from '../../types/vehiculos'

interface ContextoLayout {
  abrirMenu?: () => void
}

/** Etapas que ocupan una bahía del taller. */
const ESTADOS_EN_TALLER: ReadonlyArray<EstadoOrden> = [
  'Recibido',
  'Diagnostico',
  'Reparacion',
]

const ETAPAS_VISIBLES: ReadonlyArray<EstadoOrden> = [
  'Recibido',
  'Diagnostico',
  'Reparacion',
  'Listo',
  'Entregado',
  'Cancelado',
]

const COLOR_ETAPA: Record<EstadoOrden, string> = {
  Recibido: 'bg-slate-400',
  Diagnostico: 'bg-slate-600',
  Reparacion: 'bg-amber-500',
  Listo: 'bg-positive',
  Entregado: 'bg-slate-700',
  Cancelado: 'bg-negative',
}

/** Paleta sobria de las gráficas (APEX GP Premium): grises + dorado. */
const COLOR_ETAPA_HEX: Record<EstadoOrden, string> = {
  Recibido: '#94a3b8',
  Diagnostico: '#64748b',
  Reparacion: '#f59e0b',
  Listo: '#10b981',
  Entregado: '#525252',
  Cancelado: '#b91c1c',
}

const COLOR_LINEA = '#f59e0b'

/** Tooltip de recharts con los colores del tema oscuro. */
const ESTILO_TOOLTIP = {
  backgroundColor: '#171717',
  border: '1px solid rgba(255, 255, 255, 0.09)',
  borderRadius: 8,
  fontSize: 12,
  color: '#f5f5f5',
} as const

const ESTILO_EJE = { fill: '#737373', fontSize: 11 } as const

interface Indicador {
  id: string
  etiqueta: string
  valor: string
  detalle: string
  icono: LucideIcon
  tono?: 'positivo' | 'alerta' | 'critico'
}

/**
 * Estilos de estado para las tarjetas KPI (APEX GP Premium): borde gris
 * oscuro con sombra suave. Solo el icono y el número pueden llevar un
 * toque de color (gris claro o dorado sutil en las alertas).
 */
const TONO_KPI: Record<
  NonNullable<Indicador['tono']>,
  { borde: string; acento: string; icono: string; valor: string }
> = {
  positivo: {
    borde: 'border-slate-800 hover:border-slate-700',
    acento: 'bg-slate-600',
    icono: 'border-slate-700 bg-white/[0.03] text-slate-300',
    valor: 'text-foreground',
  },
  alerta: {
    borde: 'border-slate-800 hover:border-slate-700',
    acento: 'bg-amber-500/80',
    icono: 'border-amber-500/25 bg-amber-500/10 text-amber-300',
    valor: 'text-amber-300',
  },
  critico: {
    borde: 'border-slate-800 hover:border-slate-700',
    acento: 'bg-slate-600',
    icono: 'border-slate-700 bg-white/[0.03] text-slate-300',
    valor: 'text-foreground',
  },
}

interface Alerta {
  id: string
  titulo: string
  detalle: string
  ruta: string
  tono: 'alerta' | 'info'
}

function hoyIso(): string {
  return new Date().toISOString().slice(0, 10)
}

function diasEnTaller(orden: Orden): number {
  return Math.max(diasEntre(orden.created_at.slice(0, 10), hoyIso()), 0)
}

/**
 * Tablero principal con datos reales de la API.
 *
 * Antes esta pantalla mostraba cifras inventadas (facturación, pólizas y
 * "perspectivas de IA"). Ahora resume lo que existe en la base: órdenes por
 * etapa, clientes e inventario bajo.
 */
export function Dashboard() {
  const contexto = useOutletContext<ContextoLayout | null>()
  const { usuario } = useAuth()
  const rol = usuario?.rol ?? 'Recepcion'
  const puedeGestionar = rol === 'Administrador' || rol === 'Recepcion'

  const [ordenes, setOrdenes] = useState<Orden[]>([])
  const [clientes, setClientes] = useState<Cliente[]>([])
  const [vehiculos, setVehiculos] = useState<Vehiculo[]>([])
  const [refacciones, setRefacciones] = useState<RefaccionDisponible[]>([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [recarga, setRecarga] = useState(0)

  useEffect(() => {
    let vigente = true
    setCargando(true)
    setError(null)

    Promise.allSettled([
      listarOrdenes({ limit: 200 }),
      listarClientes({ limit: 200 }),
      listarVehiculos({ limit: 200 }),
      listarRefacciones({ disponibles: false, limit: 200 }),
    ])
      .then(([resOrdenes, resClientes, resVehiculos, resRefacciones]) => {
        if (!vigente) {
          return
        }

        if (resOrdenes.status === 'fulfilled') {
          setOrdenes(resOrdenes.value)
        } else {
          setError(
            'No se pudieron cargar las órdenes. Revisa que la API esté en línea y vuelve a intentar.',
          )
        }

        setClientes(
          resClientes.status === 'fulfilled' ? resClientes.value : [],
        )
        setVehiculos(
          resVehiculos.status === 'fulfilled' ? resVehiculos.value : [],
        )
        setRefacciones(
          resRefacciones.status === 'fulfilled' ? resRefacciones.value : [],
        )
      })
      .finally(() => {
        if (vigente) {
          setCargando(false)
        }
      })

    return () => {
      vigente = false
    }
  }, [recarga])

  const actualizar = useCallback(() => setRecarga((valor) => valor + 1), [])

  const resumen = useMemo(() => {
    const enTaller = ordenes.filter((orden) =>
      ESTADOS_EN_TALLER.includes(orden.estado),
    )
    const listas = ordenes.filter((orden) => orden.estado === 'Listo')
    const vip = clientes.filter((cliente) => cliente.categoria === 'VIP')
    const stockBajo = refacciones.filter(
      (refaccion) => refaccion.stock_actual <= refaccion.stock_minimo,
    )

    return { enTaller, listas, vip, stockBajo }
  }, [ordenes, clientes, refacciones])

  const indicadores = useMemo<Indicador[]>(() => {
    const base: Indicador[] = [
      {
        id: 'taller',
        etiqueta: 'Autos en taller',
        valor: String(resumen.enTaller.length),
        detalle: 'Recibidos, en diagnóstico o reparación',
        icono: Wrench,
      },
      {
        id: 'listas',
        etiqueta: 'Listos para entrega',
        valor: String(resumen.listas.length),
        detalle: 'Esperando que el cliente recoja',
        icono: CheckCircle2,
        tono: resumen.listas.length > 0 ? 'positivo' : undefined,
      },
      {
        id: 'ordenes',
        etiqueta: 'Órdenes registradas',
        valor: String(ordenes.length),
        detalle: 'Visibles para tu rol',
        icono: ClipboardList,
      },
      {
        id: 'clientes',
        etiqueta: 'Clientes activos',
        valor: String(clientes.length),
        detalle: `${resumen.vip.length} con categoría VIP`,
        icono: Users,
      },
      {
        id: 'vehiculos',
        etiqueta: 'Vehículos registrados',
        valor: String(vehiculos.length),
        detalle: 'Flotilla dada de alta en el taller',
        icono: CarFront,
      },
    ]

    if (puedeGestionar) {
      base.push({
        id: 'stock',
        etiqueta: 'Refacciones por reponer',
        valor: String(resumen.stockBajo.length),
        detalle: 'Con existencia en el mínimo o menos',
        icono: PackageX,
        tono:
          resumen.stockBajo.length >= 5
            ? 'critico'
            : resumen.stockBajo.length > 0
              ? 'alerta'
              : undefined,
      })
    }

    return base
  }, [
    resumen,
    ordenes.length,
    clientes.length,
    vehiculos.length,
    puedeGestionar,
  ])

  const alertas = useMemo<Alerta[]>(() => {
    const lista: Alerta[] = []

    ordenes
      .filter(
        (orden) =>
          ESTADOS_EN_TALLER.includes(orden.estado) && diasEnTaller(orden) >= 5,
      )
      .sort((a, b) => diasEnTaller(b) - diasEnTaller(a))
      .slice(0, 3)
      .forEach((orden) => {
        const dias = diasEnTaller(orden)
        lista.push({
          id: `orden-${orden.id}`,
          titulo: `ORD-${String(orden.id).padStart(4, '0')} · ${orden.vehiculo_placas}`,
          detalle: `${dias} ${dias === 1 ? 'día' : 'días'} en taller · ${orden.estado === 'Diagnostico' ? 'Diagnóstico' : orden.estado === 'Reparacion' ? 'Reparación' : 'Recibido'}`,
          ruta: `/ordenes/${orden.id}`,
          tono: 'alerta',
        })
      })

    resumen.listas.slice(0, 3).forEach((orden) => {
      lista.push({
        id: `lista-${orden.id}`,
        titulo: `ORD-${String(orden.id).padStart(4, '0')} lista para entrega`,
        detalle: `${orden.vehiculo_marca} ${orden.vehiculo_modelo} · ${orden.vehiculo_placas}`,
        ruta: `/ordenes/${orden.id}`,
        tono: 'info',
      })
    })

    if (puedeGestionar) {
      resumen.stockBajo.slice(0, 3).forEach((refaccion) => {
        lista.push({
          id: `stock-${refaccion.id}`,
          titulo: refaccion.nombre,
          detalle: `${refaccion.stock_actual} en existencia · mínimo ${refaccion.stock_minimo}`,
          ruta: '/inventario',
          tono: 'alerta',
        })
      })
    }

    return lista
  }, [ordenes, resumen.listas, resumen.stockBajo, puedeGestionar])

  const recientes = useMemo(
    () =>
      [...ordenes]
        .sort(
          (a, b) =>
            new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime(),
        )
        .slice(0, 5),
    [ordenes],
  )

  const totalEtapas = Math.max(ordenes.length, 1)

  // Área: órdenes creadas en cada uno de los últimos 6 meses (sirve para los
  // 3 roles; el total en dinero es null para Mecánico, por eso se cuenta).
  const datosMensuales = useMemo(() => {
    const hoy = new Date()
    return Array.from({ length: 6 }, (_, i) => startOfMonth(subMonths(hoy, 5 - i))).map(
      (inicio) => {
        const fin = subMonths(inicio, -1)
        const cantidad = ordenes.filter((orden) => {
          const fecha = new Date(orden.created_at)
          return fecha >= inicio && fecha < fin
        }).length
        const etiqueta = format(inicio, 'MMM', { locale: es })
        return {
          mes: etiqueta.charAt(0).toUpperCase() + etiqueta.slice(1),
          ordenes: cantidad,
        }
      },
    )
  }, [ordenes])

  // Pastel: distribución de órdenes por estado (solo estados con datos).
  const datosEstados = useMemo(
    () =>
      ETAPAS_VISIBLES.map((etapa) => ({
        estado:
          etapa === 'Diagnostico'
            ? 'Diagnóstico'
            : etapa === 'Reparacion'
              ? 'Reparación'
              : etapa,
        cantidad: ordenes.filter((orden) => orden.estado === etapa).length,
        color: COLOR_ETAPA_HEX[etapa],
      })).filter((dato) => dato.cantidad > 0),
    [ordenes],
  )

  return (
    <div className="mx-auto w-full max-w-[1500px]">
      <DashboardHeader
        onAbrirMenu={contexto?.abrirMenu}
        onActualizar={actualizar}
        actualizando={cargando}
      />

      <div className="space-y-5 px-4 pb-8 xl:px-6">
        {error ? (
          <div
            role="alert"
            className="flex flex-col gap-3 rounded-panel border border-negative/30 bg-negative/5 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
          >
            <p className="text-[12px] leading-5 text-negative">{error}</p>
            <button
              type="button"
              onClick={actualizar}
              className={clasesBoton('secundario', 'px-3 py-1.5 text-xs')}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Reintentar
            </button>
          </div>
        ) : null}

        {cargando && ordenes.length === 0 ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 4 }, (_, indice) => (
              <div
                key={indice}
                className="flex animate-pulse flex-col gap-3 rounded-panel border border-line bg-panel px-4 py-5 shadow-[0_14px_30px_-22px_rgba(0,0,0,0.8)]"
              >
                <div className="h-9 w-9 rounded-[10px] bg-white/[0.06]" />
                <div className="h-3 w-24 rounded bg-white/[0.06]" />
                <div className="h-7 w-16 rounded bg-white/[0.06]" />
                <div className="h-3 w-32 rounded bg-white/[0.06]" />
              </div>
            ))}
          </div>
        ) : (
          <section
            aria-label="Indicadores del taller"
            className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3"
          >
            {indicadores.map(({ id, etiqueta, valor, detalle, icono: Icono, tono }) => {
              const estilos = tono ? TONO_KPI[tono] : null
              return (
                <div
                  key={id}
                  className={`relative flex min-w-0 flex-col overflow-hidden rounded-panel border bg-panel px-4 py-4 shadow-[0_14px_30px_-22px_rgba(0,0,0,0.8)] transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[0_22px_44px_-24px_rgba(0,0,0,0.9)] ${
                    estilos ? estilos.borde : 'border-line hover:border-line-strong'
                  }`}
                >
                  {estilos ? (
                    <span
                      aria-hidden="true"
                      className={`absolute inset-y-0 left-0 w-[3px] ${estilos.acento}`}
                    />
                  ) : null}
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate text-[11px] font-medium tracking-wide text-muted">
                      {etiqueta}
                    </p>
                    <span
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] border ${
                        estilos ? estilos.icono : 'border-line bg-white/[0.03] text-muted'
                      }`}
                    >
                      <Icono className="h-5 w-5" strokeWidth={1.7} />
                    </span>
                  </div>
                  <p
                    className={`mt-3 text-[26px] leading-none font-bold tracking-tight tabular-nums ${
                      estilos ? estilos.valor : 'text-foreground'
                    }`}
                  >
                    {valor}
                  </p>
                  <p className="mt-2 truncate text-[10.5px] text-faint">{detalle}</p>
                </div>
              )
            })}
          </section>
        )}

        {puedeGestionar ? (
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to="/ordenes/nuevo"
              className="inline-flex items-center justify-center gap-2 rounded-panel bg-amber-400 px-3 py-2 text-xs font-bold text-slate-950 transition hover:bg-amber-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300"
            >
              <Plus className="h-3.5 w-3.5" />
              Nueva orden
            </Link>
            <Link to="/clientes/nuevo" className={clasesBoton('secundario', 'px-3 py-2 text-xs')}>
              <Users className="h-3.5 w-3.5" />
              Nuevo cliente
            </Link>
            <Link to="/ordenes" className={clasesBoton('secundario', 'px-3 py-2 text-xs')}>
              <ClipboardList className="h-3.5 w-3.5" />
              Ver todas las órdenes
            </Link>
          </div>
        ) : null}

        {/* Gráficas interactivas: área con órdenes por mes y pastel por estado */}
        <div className="grid gap-5 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
          <Panel className="overflow-hidden">
            <PanelCabecera
              titulo="Órdenes por mes"
              descripcion="Órdenes creadas en los últimos 6 meses."
            />
            {ordenes.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <Inbox className="mx-auto h-5 w-5 text-faint" strokeWidth={1.7} />
                <p className="mt-3 text-[13px] font-medium text-foreground">
                  Todavía no hay órdenes registradas
                </p>
                <p className="mt-1 text-[11px] text-muted">
                  La gráfica aparecerá cuando exista movimiento.
                </p>
              </div>
            ) : (
              <div className="h-[260px] px-2 py-4">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={datosMensuales}
                    margin={{ top: 8, right: 12, left: -12, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="degradadoOrdenesMes" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor={COLOR_LINEA} stopOpacity={0.22} />
                        <stop offset="100%" stopColor={COLOR_LINEA} stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
                    <XAxis
                      dataKey="mes"
                      tickLine={false}
                      axisLine={{ stroke: 'var(--color-line)' }}
                      tick={ESTILO_EJE}
                    />
                    <YAxis
                      tickLine={false}
                      axisLine={false}
                      tick={ESTILO_EJE}
                      allowDecimals={false}
                    />
                    <Tooltip
                      contentStyle={ESTILO_TOOLTIP}
                      labelStyle={{ color: '#a1a1a1', marginBottom: 4 }}
                      cursor={{ stroke: 'rgba(255,255,255,0.15)' }}
                    />
                    <Area
                      type="monotone"
                      dataKey="ordenes"
                      name="Órdenes creadas"
                      stroke={COLOR_LINEA}
                      strokeWidth={2}
                      fill="url(#degradadoOrdenesMes)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </Panel>

          <Panel className="overflow-hidden">
            <PanelCabecera
              titulo="Órdenes por estado"
              descripcion="Distribución actual por etapa del flujo."
            />
            {datosEstados.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <Inbox className="mx-auto h-5 w-5 text-faint" strokeWidth={1.7} />
                <p className="mt-3 text-[13px] font-medium text-foreground">
                  Sin órdenes para graficar
                </p>
                <p className="mt-1 text-[11px] text-muted">
                  El pastel aparecerá con la primera orden.
                </p>
              </div>
            ) : (
              <div className="h-[260px] py-4">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={datosEstados}
                      dataKey="cantidad"
                      nameKey="estado"
                      innerRadius={52}
                      outerRadius={82}
                      paddingAngle={3}
                      stroke="none"
                    >
                      {datosEstados.map((dato) => (
                        <Cell key={dato.estado} fill={dato.color} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={ESTILO_TOOLTIP} labelStyle={{ color: '#a1a1a1' }} />
                    <Legend
                      iconType="circle"
                      iconSize={8}
                      wrapperStyle={{ fontSize: 11, color: '#a1a1a1', paddingTop: 8 }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </Panel>
        </div>

        <div className="grid gap-5 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
          <Panel>
            <PanelCabecera
              titulo="Órdenes por etapa"
              descripcion="Distribución actual del flujo del taller."
              extra={
                <Link
                  to="/ordenes"
                  className="inline-flex items-center gap-1 text-[11px] font-medium text-muted transition hover:text-foreground"
                >
                  Ver tablero
                  <ArrowRight className="h-3 w-3" />
                </Link>
              }
            />

            {ordenes.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <Inbox className="mx-auto h-5 w-5 text-faint" strokeWidth={1.7} />
                <p className="mt-3 text-[13px] font-medium text-foreground">
                  Todavía no hay órdenes registradas
                </p>
                <p className="mt-1 text-[11px] text-muted">
                  {puedeGestionar
                    ? 'Crea la primera orden desde el botón "Nueva orden".'
                    : 'Cuando te asignen una orden aparecerá aquí.'}
                </p>
              </div>
            ) : (
              <div className="space-y-4 px-4 py-4 sm:px-5">
                {ETAPAS_VISIBLES.map((etapa) => {
                  const cantidad = ordenes.filter(
                    (orden) => orden.estado === etapa,
                  ).length
                  const porcentaje = Math.round((cantidad / totalEtapas) * 100)

                  return (
                    <div key={etapa}>
                      <div className="flex items-center justify-between gap-3 text-[11px]">
                        <span className="font-medium text-muted">
                          {etapa === 'Diagnostico'
                            ? 'Diagnóstico'
                            : etapa === 'Reparacion'
                            ? 'Reparación'
                            : etapa}
                        </span>
                        <span className="text-faint tabular-nums">
                          {cantidad} · {porcentaje}%
                        </span>
                      </div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                        <div
                          className={`h-full rounded-full ${COLOR_ETAPA[etapa]}`}
                          style={{ width: `${porcentaje}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </Panel>

          <Panel>
            <PanelCabecera
              titulo="Requiere atención"
              descripcion="Pendientes calculados con los datos actuales."
              extra={
                <AlertTriangle className="h-3.5 w-3.5 text-faint" strokeWidth={1.7} />
              }
            />

            {alertas.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <ShieldCheck
                  className="mx-auto h-5 w-5 text-positive"
                  strokeWidth={1.7}
                />
                <p className="mt-3 text-[13px] font-medium text-foreground">
                  Todo en orden
                </p>
                <p className="mt-1 text-[11px] text-muted">
                  No hay retrasos ni existencias críticas.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-line">
                {alertas.map((alerta) => (
                  <Link
                    key={alerta.id}
                    to={alerta.ruta}
                    className="flex items-start gap-3 px-4 py-3 transition hover:bg-white/[0.03] sm:px-5"
                  >
                    <span
                      className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border ${
                        alerta.tono === 'alerta'
                          ? 'border-negative/30 bg-negative/10 text-negative'
                          : 'border-amber-400/30 bg-amber-400/10 text-amber-300'
                      }`}>
                    {alerta.tono === 'alerta' ? (
                      <AlertTriangle className="h-3 w-3" />
                    ) : (
                      <Crown className="h-3 w-3" />
                    )}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-[12px] font-medium text-foreground">
                        {alerta.titulo}
                      </span>
                      <span className="mt-0.5 block truncate text-[10.5px] text-faint">
                        {alerta.detalle}
                      </span>
                    </span>
                    <ArrowRight className="mt-1 h-3 w-3 shrink-0 text-faint" />
                  </Link>
                ))}
              </div>
            )}
          </Panel>
        </div>

        <Panel>
          <PanelCabecera
            titulo="Últimas órdenes actualizadas"
            descripcion="Los movimientos más recientes del taller."
            extra={
              <Link
                to="/ordenes"
                className="inline-flex items-center gap-1 text-[11px] font-medium text-muted transition hover:text-foreground"
              >
                Ver todas
                <ArrowRight className="h-3 w-3" />
              </Link>
            }
          />

          {recientes.length === 0 ? (
            <div className="px-6 py-12 text-center">
              <Inbox className="mx-auto h-5 w-5 text-faint" strokeWidth={1.7} />
              <p className="mt-3 text-[13px] font-medium text-foreground">
                Sin órdenes para mostrar
              </p>
              <p className="mt-1 text-[11px] text-muted">
                Aquí verás el último movimiento de cada orden.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-[12px]">
                <thead className="border-b border-line-strong bg-white/[0.02] text-[10px] tracking-[0.08em] text-faint uppercase">
                  <tr>
                    <th className="px-4 py-3 font-semibold sm:px-5">Orden</th>
                    <th className="px-4 py-3 font-semibold">Vehículo</th>
                    <th className="px-4 py-3 font-semibold">Cliente</th>
                    <th className="px-4 py-3 font-semibold">Etapa</th>
                    <th className="px-4 py-3 font-semibold">Actualizada</th>
                    <th className="px-4 py-3 text-right font-semibold sm:px-5">
                      Total
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {recientes.map((orden) => (
                    <tr key={orden.id} className="transition-colors hover:bg-white/[0.04]">
                      <td className="px-4 py-3.5 sm:px-5">
                        <Link
                          to={`/ordenes/${orden.id}`}
                          className="font-semibold text-amber-300 tabular-nums transition-colors hover:text-amber-200 hover:underline"
                        >
                          ORD-{String(orden.id).padStart(4, '0')}
                        </Link>
                      </td>
                      <td className="px-4 py-3.5 text-muted">
                        <span className="block font-medium text-foreground">
                          {orden.vehiculo_marca} {orden.vehiculo_modelo}
                        </span>
                        <span className="text-[10px] text-faint">
                          {orden.vehiculo_placas}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-muted">{orden.cliente_nombre}</td>
                      <td className="px-4 py-3.5">
                        <EtiquetaOrden estado={orden.estado} />
                      </td>
                      <td className="px-4 py-3.5 text-muted">
                        {formatearFechaCorta(orden.updated_at.slice(0, 10))}
                      </td>
                      <td className="px-4 py-3.5 text-right font-medium tabular-nums text-foreground sm:px-5">
                        {orden.total === null ? (
                          <span className="font-normal text-faint">No visible</span>
                        ) : (
                          formatearMoneda(Number(orden.total))
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      </div>
    </div>
  )
}