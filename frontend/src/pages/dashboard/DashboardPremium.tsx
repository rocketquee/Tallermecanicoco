/** Dashboard Premium - Panel completo para Administrador (Bloque 6). */

import { useEffect, useState } from 'react'
import {
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ComposedChart,
} from 'recharts'
import {
  AlertTriangle,
  Car,
  DollarSign,
  Download,
  Loader2,
  Package,
  Star,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { formatearMoneda } from '../../lib/formato'
import { obtenerDashboardPremium, exportarReporte, descargarBlob } from '../../services/dashboard'
import type {
  DashboardPremiumOut,
  ExportRequest,
  TipoExportacion,
} from '../../types/dashboard'

/** Paleta sobria (APEX GP Premium): dorado + grises elegantes. */
const COLORS = [
  '#f59e0b', // amber-500 (acento principal)
  '#94a3b8', // slate-400
  '#64748b', // slate-500
  '#d6d3d1', // stone-300
  '#a8a29e', // stone-400
  '#b45309', // amber-700
  '#cbd5e1', // slate-300
  '#78716c', // stone-500
]

const ETAPA_COLORS: Record<string, string> = {
  Recibido: '#94a3b8',
  Diagnostico: '#64748b',
  Reparacion: '#f59e0b',
  Listo: '#10b981',
  Entregado: '#525252',
  Cancelado: '#b91c1c',
}

function CardIcon({ icon: Icon, color, children }: { icon: LucideIcon; color: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-3">
      <div className="p-2 rounded-xl bg-white/10" style={{ backgroundColor: `${color}20` }}>
        <Icon className="h-5 w-5" style={{ color }} strokeWidth={2} />
      </div>
      <div>{children}</div>
    </div>
  )
}

function MetricCard({
  icon,
  color,
  label,
  value,
  subValue,
  trend,
}: {
  icon: LucideIcon
  color: string
  label: string
  value: string | number
  subValue?: string
  trend?: string
}) {
  return (
    <Panel>
      <div className="p-5 space-y-3">
        <CardIcon icon={icon} color={color}>
          <p className="text-[11px] font-medium tracking-wide uppercase text-faint">{label}</p>
        </CardIcon>
        <div>
          <p className="text-[28px] font-bold tracking-tight text-foreground tabular-nums">{value}</p>
          {subValue && <p className="text-[12px] text-muted mt-1">{subValue}</p>}
          {trend && <p className="text-[11px] text-emerald-500 mt-1">{trend}</p>}
        </div>
      </div>
    </Panel>
  )
}

function ChartPanel({
  title,
  description,
  children,
  className = '',
}: {
  title: string
  description?: string
  children: React.ReactNode
  className?: string
}) {
  return (
    <Panel className={className}>
      <PanelCabecera titulo={title} descripcion={description} />
      <div className="p-5 h-[300px] bg-panel">{children}</div>
    </Panel>
  )
}

export function DashboardPremium() {
  const [dashboard, setDashboard] = useState<DashboardPremiumOut | null>(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [exportando, setExportando] = useState<TipoExportacion | null>(null)

  const cargar = async () => {
    setCargando(true)
    setError(null)
    try {
      const data = await obtenerDashboardPremium()
      setDashboard(data)
    } catch (err) {
      setError('No se pudo cargar el dashboard premium')
      console.error(err)
    } finally {
      setCargando(false)
    }
  }

  useEffect(() => {
    cargar()
  }, [])

  const handleExportar = async (tipo: TipoExportacion, reporte: ExportRequest['reporte']) => {
    setExportando(tipo)
    try {
      const blob = await exportarReporte({ tipo, reporte })
      const fecha = new Date().toISOString().split('T')[0]
      descargarBlob(blob, `${reporte}_${fecha}.${tipo === 'excel' ? 'xlsx' : 'pdf'}`)
    } catch (err) {
      console.error(err)
      alert('Error al exportar: ' + (err instanceof Error ? err.message : 'Error desconocido'))
    } finally {
      setExportando(null)
    }
  }

  if (cargando) {
    return (
      <div className="mx-auto w-full max-w-7xl space-y-5">
        <EncabezadoPagina
          etiqueta="Administración"
          titulo="Dashboard Premium"
          descripcion="Cargando métricas…"
        />
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Panel key={i} className="h-32 animate-pulse">
              <div className="h-full" />
            </Panel>
          ))}
        </div>
      </div>
    )
  }

  if (error || !dashboard) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-5 text-center">
        <AlertTriangle className="h-12 w-12 mx-auto text-negative" />
        <p className="text-lg font-medium">No se pudo cargar el dashboard</p>
        <Boton onClick={cargar} className="mt-4">Reintentar</Boton>
      </div>
    )
  }

  const d = dashboard

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Administración"
        titulo="Dashboard Premium"
        descripcion={`Métricas en tiempo real del taller. Actualizado: ${d.actualizado_en ? new Date(d.actualizado_en).toLocaleString() : '—'}`}
        acciones={
          <Boton
            variante="secundario"
            onClick={cargar}
            disabled={cargando}
          >
            <Loader2 className={`h-3.5 w-3.5 ${cargando ? 'animate-spin' : ''}`} />
            Actualizar
          </Boton>
        }
      />

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          icon={Car}
          color="#94a3b8"
          label="Autos en taller"
          value={d.ocupacion.autos_dentro}
          subValue={`${d.ocupacion.porcentaje}% de capacidad (${d.ocupacion.capacidad_maxima} max)`}
          trend={d.ocupacion.alerta_lleno ? '⚠ Taller cerca del límite' : undefined}
        />
        <MetricCard
          icon={DollarSign}
          color="#10b981"
          label="Facturado esta semana"
          value={formatearMoneda(Number(d.facturado_semana.facturado))}
          subValue={`Pendiente cobro: ${formatearMoneda(Number(d.facturado_semana.pendiente_cobro))}`}
        />
        <MetricCard
          icon={Star}
          color="#f59e0b"
          label="Satisfacción promedio"
          value={(d.satisfaccion?.promedio ?? 0).toFixed(1)}
          subValue={`${d.satisfaccion.total_encuestas} encuestas · ${d.satisfaccion.insatisfechos} insatisfechos`}
        />
        <MetricCard
          icon={Package}
          color="#cbd5e1"
          label="Valor en custodia"
          value={formatearMoneda(Number(d.valor_en_custodia.valor))}
          subValue={`${d.valor_en_custodia.cantidad_autos} vehículos`}
        />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <ChartPanel
          title="Ocupación del taller"
          description="Autos dentro vs capacidad máxima (10 bahías)"
          className="lg:col-span-2"
        >
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={[
                { nombre: 'Ocupados', valor: d.ocupacion.autos_dentro },
                { nombre: 'Disponibles', valor: d.ocupacion.capacidad_maxima - d.ocupacion.autos_dentro },
              ]}
            >
              <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
              <XAxis dataKey="nombre" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} domain={[0, d.ocupacion.capacidad_maxima + 2]} />
              <Tooltip formatter={(v) => [`${v} autos`, '']} />
              <Legend />
              <Bar dataKey="valor" name="Bahías" radius={[4, 4, 0, 0]}>
                <Cell fill="#f59e0b" />
                <Cell fill="#475569" />
              </Bar>
            </ComposedChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel
          title="Autos por etapa"
          description="Distribución actual de órdenes en el flujo del taller"
        >
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={d.autos_por_etapa}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={100}
                paddingAngle={2}
                dataKey="cantidad"
                nameKey="etapa"
                label={({ name, value, percent }) => `${name}: ${value} (${((percent ?? 0) * 100).toFixed(0)}%)`}
                labelLine={false}
              >
                {d.autos_por_etapa.map((e, i) => {
                  return <Cell key={e.etapa} fill={ETAPA_COLORS[e.etapa] || COLORS[i % COLORS.length]} />;
                })}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel
          title="Piezas que llegan esta semana"
          description="Compras en estado 'Enviada' con fecha estimada ≤ 7 días"
        >
          {d.piezas_que_llegan.length === 0 ? (
            <div className="flex items-center justify-center h-full text-faint">
              <Package className="h-12 w-12" /> No hay piezas en camino
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={d.piezas_que_llegan} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis
                  dataKey="refaccion_nombre"
                  type="category"
                  width={140}
                  tick={{ fontSize: 11 }}
                  tickMargin={5}
                />
                <Tooltip
                  formatter={(v, name) => [
                    v,
                    name === 'cantidad' ? 'Cantidad' : name === 'proveedor' ? 'Proveedor' : 'Llegada',
                  ]}
                />
                <Legend />
                <Bar dataKey="cantidad" fill="#94a3b8" radius={[0, 4, 4, 0]} name="Cantidad">
                  {d.piezas_que_llegan.map((p, i) => {
                    return <Cell key={p.compra_id} fill={COLORS[i % COLORS.length]} />;
                  })}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartPanel>

        <ChartPanel
          title="Órdenes esperando autorización"
          description="Requieren aprobación del administrador por monto > $250,000"
        >
          {d.ordenes_esperando_autorizacion.length === 0 ? (
            <div className="flex items-center justify-center h-full text-faint">
              <Star className="h-12 w-12" /> Sin autorizaciones pendientes
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={d.ordenes_esperando_autorizacion} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
                <XAxis type="number" tick={{ fontSize: 11 }} tickFormatter={formatearMoneda} />
                <YAxis
                  dataKey="orden_numero"
                  type="category"
                  width={100}
                  tick={{ fontSize: 11 }}
                />
                <Tooltip
                  formatter={(v, name) => [
                    formatearMoneda(Number(v)),
                    name === 'total_estimado' ? 'Monto' : name === 'cliente' ? 'Cliente' : 'Vehículo',
                  ]}
                />
                <Legend />
                <Bar dataKey="total_estimado" fill="#f59e0b" radius={[0, 4, 4, 0]} name="Monto">
                  {d.ordenes_esperando_autorizacion.map((_, i) => {
                    return <Cell key={i} fill={COLORS[i % COLORS.length]} />;
                  })}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartPanel>

        <ChartPanel
          title="Tiempo promedio por etapa (horas)"
          description="Promedio desde historial de etapas (órdenes cerradas)"
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={d.tiempo_promedio_etapa} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis dataKey="etapa" type="category" tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v) => [`${Number(v).toFixed(1)} hrs`, 'Promedio']} />
              <Bar dataKey="promedio_horas" fill="#94a3b8" radius={[0, 4, 4, 0]} name="Horas">
                {d.tiempo_promedio_etapa.map((_, i) => {
                  return <Cell key={i} fill={COLORS[i % COLORS.length]} />;
                })}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel
          title="Satisfacción del cliente"
          description="Promedio de encuestas 1-5 estrellas al entregar"
        >
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={[
                  { name: 'Muy satisfecho (5)', value: Math.max(0, d.satisfaccion.total_encuestas - d.satisfaccion.insatisfechos - 1), color: '#10b981' },
                  { name: 'Satisfecho (3-4)', value: Math.max(0, d.satisfaccion.total_encuestas - d.satisfaccion.insatisfechos - 1), color: '#94a3b8' },
                  { name: 'Insatisfecho (1-2)', value: d.satisfaccion.insatisfechos, color: '#b91c1c' },
                ].filter(d => d.value > 0)}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={100}
                paddingAngle={3}
                dataKey="value"
                nameKey="name"
                label={({ name, value, percent }) => `${name}: ${value} (${((percent ?? 0) * 100).toFixed(0)}%)`}
              >
                <Cell fill="#10b981" />
                <Cell fill="#94a3b8" />
                <Cell fill="#b91c1c" />
              </Pie>
              <Tooltip formatter={(v) => [`${v} encuestas`, '']} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel
          title="Valor en custodia"
          description="Suma del valor aproximado de vehículos con orden activa"
        >
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <p className="text-[48px] font-bold tracking-tight text-foreground tabular-nums">
                {formatearMoneda(Number(d.valor_en_custodia.valor))}
              </p>
              <p className="mt-2 text-muted">{d.valor_en_custodia.cantidad_autos} vehículos en taller</p>
              <div className="mt-4 h-4 w-full max-w-xs mx-auto rounded-full bg-white/10 overflow-hidden">
                <div
                  className="h-full rounded-full bg-amber-500 transition-[width] duration-500"
                  style={{ width: `${Math.min(100, d.ocupacion.porcentaje * 1.5)}%` }}
                />
              </div>
            </div>
          </div>
        </ChartPanel>
      </div>

      <Panel>
        <PanelCabecera
          titulo="Reportes exportables"
          descripcion="Genera Excel o PDF para la junta con el contador y la aseguradora"
        />
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead className="bg-white/[0.02] text-[10px] tracking-[0.14em] text-faint uppercase">
              <tr>
                <th className="px-4 py-3 font-medium">Reporte</th>
                <th className="px-4 py-3 font-medium">Descripción</th>
                <th className="px-4 py-3 font-medium text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {[
                { key: 'ingresos_mecanico', label: 'Ingresos y horas por mecánico', desc: 'Horas trabajadas, órdenes atendidas, ingreso total/piezas/mano de obra' },
                { key: 'carga_trabajo', label: 'Carga de trabajo', desc: 'Órdenes asignadas, en progreso, terminadas mes, horas totales' },
                { key: 'ordenes_retrasadas', label: 'Órdenes retrasadas', desc: 'Órdenes >5 días sin cambio de etapa con días en etapa actual' },
                { key: 'piezas_por_pedir', label: 'Piezas por pedir', desc: 'Stock ≤ 2 con proveedor y tiempo de entrega' },
                { key: 'margen_orden', label: 'Margen por orden', desc: 'Ingreso vs costo real (refacciones + mano de obra) con % margen' },
                { key: 'valor_custodia', label: 'Valor en custodia', desc: 'Valor total de vehículos en taller para la aseguradora' },
              ].map((r) => (
                <tr key={r.key} className="transition hover:bg-white/[0.025]">
                  <td className="px-4 py-3 font-medium">{r.label}</td>
                  <td className="px-4 py-3 text-muted">{r.desc}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <Boton
                        variante="secundario"
                        onClick={() => handleExportar('excel', r.key as ExportRequest['reporte'])}
                        disabled={exportando === 'excel'}
                      >
                        <Download className="h-3.5 w-3.5" /> Excel
                      </Boton>
                      <Boton
                        onClick={() => handleExportar('pdf', r.key as ExportRequest['reporte'])}
                        disabled={exportando === 'pdf'}
                      >
                        <Download className="h-3.5 w-3.5" /> PDF
                      </Boton>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  )
}