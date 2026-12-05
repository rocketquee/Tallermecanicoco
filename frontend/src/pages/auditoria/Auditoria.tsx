import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { RefreshCw } from 'lucide-react'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { EstadoTabla } from '../../components/ui/EstadoTabla'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { useAuth } from '../../context/useAuth'
import { mensajeDeError } from '../../services/errores'
import { listarBitacora, listarMovimientosInventario } from '../../services/auditoria'
import type { BitacoraAsiento, MovimientoInventario } from '../../types/auditoria'

type Tab = 'bitacora' | 'inventario'

// Longitud máxima del detalle visible antes de truncar (el completo queda en el tooltip)
const MAX_DETALLE = 120

/** Fecha legible: "Hoy a las 4:16 p. m.", "Ayer a las 9:02 a. m." o "04 dic 2026, 16:16". */
function formatearFecha(iso: string): string {
  const fecha = new Date(iso)
  const ahora = new Date()
  const hora = format(fecha, 'h:mm a', { locale: es })
  const ayer = new Date(ahora)
  ayer.setDate(ahora.getDate() - 1)
  if (fecha.toDateString() === ahora.toDateString()) return `Hoy a las ${hora}`
  if (fecha.toDateString() === ayer.toDateString()) return `Ayer a las ${hora}`
  return format(fecha, "dd MMM yyyy, HH:mm", { locale: es })
}

// Colores de la pastilla según la acción
const ACCION_ESTILO: Record<string, string> = {
  Creacion: 'bg-positive/10 text-positive border-positive/20',
  Actualizacion: 'bg-sky-400/10 text-sky-300 border-sky-400/20',
  Autorizacion: 'bg-amber-400/10 text-amber-300 border-amber-400/20',
  Cancelacion: 'bg-negative/10 text-negative border-negative/20',
  Eliminacion: 'bg-negative/10 text-negative border-negative/20',
}

const ACCION_ETIQUETA: Record<string, string> = {
  Creacion: 'Creación',
  Actualizacion: 'Actualización',
  Autorizacion: 'Autorización',
  Cancelacion: 'Cancelación',
  Eliminacion: 'Eliminación',
}

function etiquetaAccion(accion: string): string {
  return ACCION_ETIQUETA[accion] ?? accion.replaceAll('_', ' ')
}

function claseAccion(accion: string): string {
  return ACCION_ESTILO[accion] ?? 'bg-white/[0.04] text-muted border-line'
}

/** Oculta el texto técnico del token: los asientos de sesión se ven como "Cierre de sesión". */
function detalleBonito(asiento: BitacoraAsiento): string {
  if (asiento.tabla_afectada === 'tokens_revocados') return 'Cierre de sesión'
  return asiento.detalle ?? '—'
}

export function Auditoria() {
  const { usuario } = useAuth()
  const [tab, setTab] = useState<Tab>('bitacora')
  const [bitacora, setBitacora] = useState<BitacoraAsiento[]>([])
  const [movimientos, setMovimientos] = useState<MovimientoInventario[]>([])
  const [tabla, setTabla] = useState('')
  const [refaccionId, setRefaccionId] = useState('')
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const cargar = useCallback(async () => {
    setCargando(true)
    setError(null)
    try {
      if (tab === 'bitacora') setBitacora(await listarBitacora(tabla.trim() || undefined))
      else setMovimientos(await listarMovimientosInventario(refaccionId ? Number(refaccionId) : undefined))
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo cargar la auditoría.'))
    } finally {
      setCargando(false)
    }
  }, [tab, tabla, refaccionId])

  useEffect(() => { void cargar() }, [cargar])

  if (usuario?.rol !== 'Administrador') return <Navigate to="/dashboard" replace />

  function filtrar(evento: FormEvent) {
    evento.preventDefault()
    void cargar()
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Trazabilidad"
        titulo="Auditoría"
        descripcion="Bitácora inmutable y movimientos de inventario, con usuario, fecha, motivo y registro afectado."
        acciones={<Boton variante="secundario" onClick={() => void cargar()} disabled={cargando}><RefreshCw className="h-3.5 w-3.5" />Actualizar</Boton>}
      />
      <div className="flex gap-1 rounded-panel border border-line bg-panel p-1 sm:w-fit">
        <button onClick={() => setTab('bitacora')} className={`rounded-[6px] px-3 py-2 text-[12px] ${tab === 'bitacora' ? 'bg-white/[0.07]' : 'text-muted'}`}>Bitácora</button>
        <button onClick={() => setTab('inventario')} className={`rounded-[6px] px-3 py-2 text-[12px] ${tab === 'inventario' ? 'bg-white/[0.07]' : 'text-muted'}`}>Movimientos de inventario</button>
      </div>

      <Panel>
        <PanelCabecera titulo={tab === 'bitacora' ? 'Bitácora inmutable' : 'Movimientos de inventario'} descripcion="Los registros más recientes aparecen primero." />
        <form onSubmit={filtrar} className="flex flex-wrap items-end gap-3 border-b border-line px-5 py-4">
          {tab === 'bitacora' ? (
            <div className="w-72"><CampoTexto id="filtro-tabla" etiqueta="Tabla afectada" value={tabla} onChange={(e) => setTabla(e.target.value)} placeholder="Ej. ordenes_servicio" /></div>
          ) : (
            <div className="w-72"><CampoTexto id="filtro-refaccion" etiqueta="ID de refacción" type="number" min={1} value={refaccionId} onChange={(e) => setRefaccionId(e.target.value)} /></div>
          )}
          <Boton type="submit" disabled={cargando}>Filtrar</Boton>
          <Boton variante="secundario" onClick={() => { setTabla(''); setRefaccionId('') }}>Limpiar</Boton>
        </form>

        <EstadoTabla cargando={cargando} error={error} vacio={(tab === 'bitacora' ? bitacora : movimientos).length === 0} tituloVacio="Sin registros" onReintentar={() => void cargar()}>
          <div className="overflow-x-auto">
            {tab === 'bitacora' ? (
              <table className="w-full min-w-[950px] text-left text-[12px]">
                <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Fecha</th><th className="px-4 py-3">Usuario</th><th className="px-4 py-3">Acción</th><th className="px-4 py-3">Registro</th><th className="px-4 py-3">Detalle</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {bitacora.map((asiento) => {
                    const esSesion = asiento.tabla_afectada === 'tokens_revocados'
                    const detalleCompleto = detalleBonito(asiento)
                    const detalleCorto = detalleCompleto.length > MAX_DETALLE
                      ? detalleCompleto.slice(0, MAX_DETALLE) + '…'
                      : detalleCompleto
                    return (
                      <tr key={asiento.id}>
                        <td className="whitespace-nowrap px-5 py-3 text-muted">{formatearFecha(asiento.created_at)}</td>
                        <td className="px-4 py-3">{asiento.usuario_nombre}</td>
                        <td className="px-4 py-3">
                          <span className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-medium ${claseAccion(asiento.accion)}`}>
                            {etiquetaAccion(asiento.accion)}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono">{esSesion ? 'Sesión de usuario' : `${asiento.tabla_afectada} #${asiento.registro_id}`}</td>
                        <td className="max-w-xl px-4 py-3 text-muted">
                          <span className="block truncate" title={detalleCompleto}>{detalleCorto}</span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            ) : (
              <table className="w-full min-w-[850px] text-left text-[12px]">
                <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Fecha</th><th className="px-4 py-3">Refacción</th><th className="px-4 py-3">Tipo</th><th className="px-4 py-3 text-right">Cantidad</th><th className="px-4 py-3">Usuario</th><th className="px-4 py-3">Motivo</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {movimientos.map((movimiento) => (
                    <tr key={movimiento.id}>
                      <td className="whitespace-nowrap px-5 py-3 text-muted">{formatearFecha(movimiento.created_at)}</td>
                      <td className="px-4 py-3">{movimiento.refaccion_nombre}</td>
                      <td className="px-4 py-3">{movimiento.tipo}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{movimiento.cantidad}</td>
                      <td className="px-4 py-3">{movimiento.usuario ?? '—'}</td>
                      <td className="px-4 py-3 text-muted">{movimiento.motivo}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </EstadoTabla>
      </Panel>
    </div>
  )
}
