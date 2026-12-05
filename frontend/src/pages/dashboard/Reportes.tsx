/** Reportes exportables (Bloque 6 - Panel Premium Admin). */

import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowLeft,
  BarChart2,
  CircleAlert,
  FileSpreadsheet,
  FileText,
  Loader2,
  Package,
  RefreshCw,
  TrendingUp,
  Truck,
  Users,
  Wrench,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { EtiquetaOrden } from '../../components/ui/EtiquetaOrden'
import { formatearMoneda, formatearFechaCorta } from '../../lib/formato'
import {
  reporteIngresosMecanico,
  reporteCargaTrabajo,
  reporteOrdenesRetrasadas,
  reportePiezasPorPedir,
  reporteMargenOrden,
  exportarReporte,
  descargarBlob,
} from '../../services/dashboard'
import type {
  ReporteIngresosMecanico,
  ReporteCargaTrabajo,
  ReporteOrdenesRetrasadas,
  ReportePiezasPorPedir,
  ReporteMargenOrden,
  ExportRequest,
  TipoExportacion,
  TipoReporte,
  ReporteFiltros,
} from '../../types/dashboard'
import type { EstadoOrden } from '../../types/ordenes'
import { mensajeDeError } from '../../services/errores'
import api from '../../services/api'

interface ValorCustodiaFila {
  valor: string
  moneda: string
  actualizado_en: string
}

// ============================================================
// Conversiones seguras: el backend puede devolver null/undefined
// en cualquier campo (importes, ids, fechas, porcentajes) y un
// .toString()/.toFixed() directo sobre ellos rompe la pantalla con
// "Cannot read properties of undefined".
// ============================================================

/** Convierte a número; si viene null/undefined/texto inválido devuelve 0. */
function aNumero(valor: unknown): number {
  const n = Number(valor)
  return Number.isFinite(n) ? n : 0
}

/** Número con decimales fijos, seguro ante null/undefined. */
function fmtDecimal(valor: unknown, decimales = 1): string {
  return aNumero(valor).toFixed(decimales)
}

/** Moneda MXN, segura ante null/undefined (los importes llegan como string). */
function fmtMoneda(valor: unknown): string {
  return formatearMoneda(aNumero(valor))
}

/** "#0042" para ids de orden; "—" si el dato falta. */
function fmtOrdenId(valor: unknown): string {
  if (valor === null || valor === undefined || valor === '') return '—'
  return `#${aNumero(valor).toString().padStart(4, '0')}`
}

type FilaReporte =
  | ReporteIngresosMecanico
  | ReporteCargaTrabajo
  | ReporteOrdenesRetrasadas
  | ReportePiezasPorPedir
  | ReporteMargenOrden
  | ValorCustodiaFila

async function reporteValorCustodia(): Promise<ValorCustodiaFila[]> {
  const { data } = await api.get<{ valor?: string | null }>('/dashboard/valor-custodia')
  return [{ valor: data?.valor ?? '0', moneda: 'MXN', actualizado_en: new Date().toISOString() }]
}

const REPORTES: { key: TipoReporte; label: string; icon: LucideIcon; desc: string }[] = [
  { key: 'ingresos_mecanico', label: 'Ingresos y horas por mecánico', icon: Users, desc: 'Horas trabajadas, órdenes atendidas, ingreso total/piezas/mano de obra' },
  { key: 'carga_trabajo', label: 'Carga de trabajo', icon: Wrench, desc: 'Órdenes asignadas, en progreso, terminadas mes, horas totales' },
  { key: 'ordenes_retrasadas', label: 'Órdenes retrasadas', icon: CircleAlert, desc: 'Órdenes >5 días sin cambio de etapa con días en etapa actual' },
  { key: 'piezas_por_pedir', label: 'Piezas por pedir', icon: Package, desc: 'Stock ≤ 2 con proveedor y tiempo de entrega' },
  { key: 'margen_orden', label: 'Margen por orden', icon: TrendingUp, desc: 'Ingreso vs costo real (refacciones + mano de obra) con % margen' },
  { key: 'valor_custodia', label: 'Valor en custodia', icon: Truck, desc: 'Valor total de vehículos en taller para la aseguradora' },
]

export function Reportes() {
  const [reporteActivo, setReporteActivo] = useState<TipoReporte>('ingresos_mecanico')
  const [datos, setDatos] = useState<FilaReporte[]>([])
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [exportando, setExportando] = useState<TipoExportacion | null>(null)
  const [filtros, setFiltros] = useState<ReporteFiltros>({})

  const reporteConfig = REPORTES.find(r => r.key === reporteActivo)!

  const cargar = useCallback(async () => {
    setCargando(true)
    setError(null)
    try {
      let resultado: FilaReporte[] = []
      switch (reporteActivo) {
        case 'ingresos_mecanico':
          resultado = await reporteIngresosMecanico(filtros.fecha_desde)
          break
        case 'carga_trabajo':
          resultado = await reporteCargaTrabajo(filtros)
          break
        case 'ordenes_retrasadas':
          resultado = await reporteOrdenesRetrasadas()
          break
        case 'piezas_por_pedir':
          resultado = await reportePiezasPorPedir()
          break
        case 'margen_orden':
          resultado = await reporteMargenOrden(filtros)
          break
        case 'valor_custodia':
          resultado = await reporteValorCustodia()
          break
      }
      setDatos(resultado)
    } catch (err) {
      setError(mensajeDeError(err, 'No se pudo cargar el reporte'))
    } finally {
      setCargando(false)
    }
  }, [reporteActivo, filtros])

  useEffect(() => {
    void cargar()
  }, [cargar])

  const handleExportar = async (tipo: TipoExportacion) => {
    setExportando(tipo)
    try {
      const payload: ExportRequest = { tipo, reporte: reporteActivo, filtros }
      const blob = await exportarReporte(payload)
      const fecha = new Date().toISOString().split('T')[0]
      descargarBlob(blob, `${reporteActivo}_${fecha}.${tipo === 'excel' ? 'xlsx' : 'pdf'}`)
    } catch (err) {
      console.error(err)
      alert('Error al exportar: ' + (err instanceof Error ? err.message : 'Error desconocido'))
    } finally {
      setExportando(null)
    }
  }

  const renderTabla = () => {
    if (!reporteConfig) return null

    switch (reporteActivo) {
      case 'ingresos_mecanico':
        return <TablaIngresosMecanico datos={datos as ReporteIngresosMecanico[]} />
      case 'carga_trabajo':
        return <TablaCargaTrabajo datos={datos as ReporteCargaTrabajo[]} />
      case 'ordenes_retrasadas':
        return <TablaOrdenesRetrasadas datos={datos as ReporteOrdenesRetrasadas[]} />
      case 'piezas_por_pedir':
        return <TablaPiezasPorPedir datos={datos as ReportePiezasPorPedir[]} />
      case 'margen_orden':
        return <TablaMargenOrden datos={datos as ReporteMargenOrden[]} />
      case 'valor_custodia':
        return <TablaValorCustodia datos={datos as ValorCustodiaFila[]} />
      default:
        return null
    }
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Reportes"
        titulo="Reportes"
        descripcion="Exporta a Excel o PDF para la junta con el contador y la aseguradora"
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
        <div role="alert" className="flex items-center gap-2.5 rounded-panel border border-negative/30 bg-negative/10 px-4 py-3 text-[12px] text-negative shadow-[0_12px_28px_-18px_rgba(248,113,113,0.5)]">
          <CircleAlert className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Sidebar con lista de reportes */}
      <div className="grid gap-5 lg:grid-cols-[280px_1fr]">
        {/* Panel lateral */}
        <Panel className="h-fit shadow-[0_18px_40px_-24px_rgba(0,0,0,0.65)] lg:sticky lg:top-24">
          <PanelCabecera titulo="Reportes disponibles" descripcion="Selecciona uno para ver los datos y exportar" />
          <nav className="space-y-1 p-2">
            {REPORTES.map((r) => (
              <button
                key={r.key}
                onClick={() => setReporteActivo(r.key)}
                className={`group flex w-full items-center gap-2.5 rounded-panel border px-3 py-2.5 text-left transition-all duration-150 ${
                  reporteActivo === r.key
                    ? 'border-sky-500/30 bg-sky-500/10 text-sky-400 shadow-[0_10px_24px_-14px_rgba(56,189,248,0.45)]'
                    : 'border-transparent text-faint hover:border-line hover:bg-white/[0.03] hover:text-foreground'
                }`}
              >
                <span className={`rounded-[6px] p-1.5 transition-colors ${reporteActivo === r.key ? 'bg-sky-400/10 text-sky-300' : 'bg-white/[0.04] text-faint group-hover:text-foreground'}`}>
                  <r.icon className="h-4 w-4" strokeWidth={2} />
                </span>
                <span className="truncate text-[12px] font-medium">{r.label}</span>
              </button>
            ))}
          </nav>

          {/* Filtros */}
          <div className="border-t border-line p-4 space-y-4">
            <h4 className="text-[11px] font-semibold tracking-wide uppercase text-faint">Filtros</h4>
            <div className="space-y-3">
              <CampoTexto
                id="filtro-fecha-desde"
                etiqueta="Fecha desde"
                type="date"
                value={filtros.fecha_desde || ''}
                onChange={e => setFiltros({ ...filtros, fecha_desde: e.target.value || undefined })}
              />
              <CampoTexto
                id="filtro-fecha-hasta"
                etiqueta="Fecha hasta"
                type="date"
                value={filtros.fecha_hasta || ''}
                onChange={e => setFiltros({ ...filtros, fecha_hasta: e.target.value || undefined })}
              />
              <CampoTexto
                id="filtro-mecanico"
                etiqueta="Mecánico ID"
                type="number"
                min={1}
                value={String(filtros.mecanico_id || '')}
                onChange={e => setFiltros({ ...filtros, mecanico_id: e.target.value ? Number(e.target.value) : undefined })}
                placeholder="Opcional"
              />
              <CampoTexto
                id="filtro-cliente"
                etiqueta="Cliente ID"
                type="number"
                min={1}
                value={String(filtros.cliente_id || '')}
                onChange={e => setFiltros({ ...filtros, cliente_id: e.target.value ? Number(e.target.value) : undefined })}
                placeholder="Opcional"
              />
            </div>
          </div>
        </Panel>

        {/* Contenido principal */}
        <div className="space-y-5">
          <Panel className="shadow-[0_18px_40px_-24px_rgba(0,0,0,0.65)]">
            <PanelCabecera
              titulo={reporteConfig.label}
              descripcion={reporteConfig.desc}
              extra={
                <div className="flex items-center gap-2">
                  <Boton
                    variante="secundario"
                    onClick={() => handleExportar('excel')}
                    disabled={exportando === 'excel' || cargando || datos.length === 0}
                  >
                    {exportando === 'excel' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : (
                      <>
                        <FileSpreadsheet className="h-3.5 w-3.5" /> Excel
                      </>
                    )}
                  </Boton>
                  <Boton
                    onClick={() => handleExportar('pdf')}
                    disabled={exportando === 'pdf' || cargando || datos.length === 0}
                  >
                    {exportando === 'pdf' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : (
                      <>
                        <FileText className="h-3.5 w-3.5" /> PDF
                      </>
                    )}
                  </Boton>
                </div>
              }
            />
            {cargando && datos.length === 0 ? (
              <div className="flex items-center justify-center py-16">
                <Loader2 className="h-8 w-8 animate-spin text-sky-400" />
              </div>
            ) : datos.length === 0 ? (
              <div className="m-5 flex flex-col items-center rounded-panel border border-dashed border-line py-14 text-center">
                <BarChart2 className="mb-3 h-10 w-10 text-faint" />
                <p className="text-[13px] font-medium text-muted">No hay datos para los filtros seleccionados</p>
                <p className="mt-1 text-[11px] text-faint">Ajusta el rango de fechas o limpia los filtros</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                {renderTabla()}
              </div>
            )}
          </Panel>
        </div>
      </div>
    </div>
  )
}

// ============================================================
// Tablas por reporte
// ============================================================

function TablaIngresosMecanico({ datos }: { datos: ReporteIngresosMecanico[] }) {
  return (
    <table className="w-full text-left text-[13px]">
      <thead className="border-b border-line bg-white/[0.02] text-[10px] uppercase tracking-[0.14em] text-faint">
        <tr>
          <th className="px-4 py-3 font-medium">Mecánico</th>
          <th className="px-4 py-3 text-right font-medium">Horas</th>
          <th className="px-4 py-3 text-right font-medium">Órdenes</th>
          <th className="px-4 py-3 text-right font-medium">Total</th>
          <th className="px-4 py-3 text-right font-medium">Piezas</th>
          <th className="px-4 py-3 text-right font-medium">Mano de obra</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {datos.map((d) => (
          <tr key={d.mecanico_id} className="transition-colors duration-150 hover:bg-white/[0.04]">
            <td className="px-4 py-3 font-medium">{d.mecanico_nombre ?? '—'}</td>
            <td className="px-4 py-3 text-right tabular-nums">{fmtDecimal(d.horas_trabajadas)}</td>
            <td className="px-4 py-3 text-right tabular-nums">{d.ordenes_atendidas ?? 0}</td>
            <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.ingreso_total)}</td>
            <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.ingreso_piezas)}</td>
            <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.ingreso_mano_obra)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function TablaCargaTrabajo({ datos }: { datos: ReporteCargaTrabajo[] }) {
  return (
    <table className="w-full text-left text-[13px]">
      <thead className="border-b border-line bg-white/[0.02] text-[10px] uppercase tracking-[0.14em] text-faint">
        <tr>
          <th className="px-4 py-3 font-medium">Mecánico</th>
          <th className="px-4 py-3 text-right font-medium">Asignadas</th>
          <th className="px-4 py-3 text-right font-medium">En progreso</th>
          <th className="px-4 py-3 text-right font-medium">Terminadas mes</th>
          <th className="px-4 py-3 text-right font-medium">Horas totales</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {datos.map((d) => (
          <tr key={d.mecanico_id} className="transition-colors duration-150 hover:bg-white/[0.04]">
            <td className="px-4 py-3 font-medium">{d.mecanico_nombre ?? '—'}</td>
            <td className="px-4 py-3 text-right tabular-nums">{d.ordenes_asignadas ?? 0}</td>
            <td className="px-4 py-3 text-right tabular-nums">{d.ordenes_en_progreso ?? 0}</td>
            <td className="px-4 py-3 text-right tabular-nums">{d.ordenes_terminadas_mes ?? 0}</td>
            <td className="px-4 py-3 text-right tabular-nums">{fmtDecimal(d.horas_totales)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function TablaOrdenesRetrasadas({ datos }: { datos: ReporteOrdenesRetrasadas[] }) {
  return (
    <table className="w-full text-left text-[13px]">
      <thead className="border-b border-line bg-white/[0.02] text-[10px] uppercase tracking-[0.14em] text-faint">
        <tr>
          <th className="px-4 py-3 font-medium">Orden</th>
          <th className="px-4 py-3 font-medium">Cliente</th>
          <th className="px-4 py-3 font-medium">Vehículo</th>
          <th className="px-4 py-3 text-center font-medium">Etapa</th>
          <th className="px-4 py-3 text-right font-medium">Días en etapa</th>
          <th className="px-4 py-3 font-medium">Mecánico</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {datos.map((d) => (
          <tr key={d.orden_id} className="transition-colors duration-150 hover:bg-white/[0.04]">
            <td className="px-4 py-3 font-mono font-medium tabular-nums">{fmtOrdenId(d.orden_id)}</td>
            <td className="px-4 py-3">{d.cliente ?? '—'}</td>
            <td className="px-4 py-3">{d.vehiculo ?? '—'}</td>
            <td className="px-4 py-3 text-center">
              {d.etapa_actual
                ? <EtiquetaOrden estado={d.etapa_actual as EstadoOrden} />
                : <span className="text-faint">—</span>}
            </td>
            <td className="px-4 py-3 text-right font-mono tabular-nums text-amber-500">{d.dias_en_etapa ?? '—'}</td>
            <td className="px-4 py-3">{d.mecanico_nombre ?? 'Sin asignar'}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function TablaPiezasPorPedir({ datos }: { datos: ReportePiezasPorPedir[] }) {
  return (
    <table className="w-full text-left text-[13px]">
      <thead className="border-b border-line bg-white/[0.02] text-[10px] uppercase tracking-[0.14em] text-faint">
        <tr>
          <th className="px-4 py-3 font-medium">Refacción</th>
          <th className="px-4 py-3 text-center font-medium">Stock</th>
          <th className="px-4 py-3 font-medium">Proveedor</th>
          <th className="px-4 py-3 text-center font-medium">Días entrega</th>
          <th className="px-4 py-3 text-right font-medium">Órdenes esperando</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {datos.map((d) => (
          <tr key={d.refaccion_id} className="transition-colors duration-150 hover:bg-white/[0.04]">
            <td className="px-4 py-3 font-medium">{d.refaccion_nombre ?? '—'}</td>
            <td className="px-4 py-3 text-center tabular-nums text-amber-500">{d.stock_actual ?? '—'}</td>
            <td className="px-4 py-3">{d.proveedor_principal ?? '—'}</td>
            <td className="px-4 py-3 text-center tabular-nums">{d.tiempo_entrega_dias ?? '—'}</td>
            <td className="px-4 py-3 text-right tabular-nums">{d.ordenes_esperando ?? 0}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function TablaMargenOrden({ datos }: { datos: ReporteMargenOrden[] }) {
  return (
    <table className="w-full text-left text-[13px]">
      <thead className="border-b border-line bg-white/[0.02] text-[10px] uppercase tracking-[0.14em] text-faint">
        <tr>
          <th className="px-4 py-3 font-medium">Orden</th>
          <th className="px-4 py-3 font-medium">Cliente</th>
          <th className="px-4 py-3 text-right font-medium">Ingreso</th>
          <th className="px-4 py-3 text-right font-medium">Costo ref.</th>
          <th className="px-4 py-3 text-right font-medium">Costo MO</th>
          <th className="px-4 py-3 text-right font-medium">Margen $</th>
          <th className="px-4 py-3 text-right font-medium">Margen %</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {datos.map((d) => {
          const margen = aNumero(d.margen_porcentaje)
          return (
            <tr key={d.orden_id ?? Math.random()} className="transition-colors duration-150 hover:bg-white/[0.04]">
              <td className="px-4 py-3 font-mono font-medium tabular-nums">{fmtOrdenId(d.orden_id)}</td>
              <td className="px-4 py-3">{d.cliente ?? '—'}</td>
              <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.ingreso_total)}</td>
              <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.costo_refacciones)}</td>
              <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.costo_mano_obra)}</td>
              <td className="px-4 py-3 text-right tabular-nums">{fmtMoneda(d.margen_bruto)}</td>
              <td className="px-4 py-3 text-right tabular-nums">
                <span className={margen >= 20 ? 'text-emerald-500' : margen >= 10 ? 'text-amber-500' : 'text-rose-500'}>
                  {fmtDecimal(margen)}%
                </span>
              </td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}

function TablaValorCustodia({ datos }: { datos: ValorCustodiaFila[] }) {
  if (!datos.length) return null
  const d = datos[0]
  const fechaCorta = d.actualizado_en ? formatearFechaCorta(d.actualizado_en.slice(0, 10)) : '—'
  return (
    <div className="text-center py-8">
      <p className="text-[10px] font-medium tracking-wide uppercase text-faint mb-2">Valor total en custodia</p>
      <p className="text-[48px] font-bold tracking-tight text-foreground tabular-nums">{fmtMoneda(d.valor)}</p>
      <p className="mt-2 text-muted">{d.moneda ?? 'MXN'} · Actualizado: {fechaCorta}</p>
    </div>
  )
}