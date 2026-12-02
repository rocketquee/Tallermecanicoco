import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { RefreshCw } from 'lucide-react'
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
                  {bitacora.map((asiento) => (
                    <tr key={asiento.id}>
                      <td className="px-5 py-3 text-muted">{new Date(asiento.created_at).toLocaleString()}</td>
                      <td className="px-4 py-3">{asiento.usuario_nombre}</td>
                      <td className="px-4 py-3">{asiento.accion}</td>
                      <td className="px-4 py-3 font-mono">{asiento.tabla_afectada} #{asiento.registro_id}</td>
                      <td className="max-w-xl px-4 py-3 text-muted">{asiento.detalle}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <table className="w-full min-w-[850px] text-left text-[12px]">
                <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Fecha</th><th className="px-4 py-3">Refacción</th><th className="px-4 py-3">Tipo</th><th className="px-4 py-3 text-right">Cantidad</th><th className="px-4 py-3">Usuario</th><th className="px-4 py-3">Motivo</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {movimientos.map((movimiento) => (
                    <tr key={movimiento.id}>
                      <td className="px-5 py-3 text-muted">{new Date(movimiento.created_at).toLocaleString()}</td>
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
