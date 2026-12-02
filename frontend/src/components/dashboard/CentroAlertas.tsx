/** Centro de Alertas - Campana en header + panel dropdown (Bloque 6). */

import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  AlertTriangle,
  Bell,
  Car,
  Clock,
  DollarSign,
  Loader2,
  Package,
  Truck,
  Wrench,
  X,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Boton } from '../ui/Boton'
import { formatearFechaCorta } from '../../lib/formato'
import { obtenerAlertas } from '../../services/dashboard'
import type { AlertasOut, AlertaItem, TipoAlerta, PrioridadAlerta } from '../../types/dashboard'

const ICONOS_ALERTA: Record<TipoAlerta, LucideIcon> = {
  orden_retrasada: AlertTriangle,
  poliza_vence: Clock,
  stock_bajo: Package,
  citas_hoy: Car,
  autorizacion_pendiente: DollarSign,
  prestamo_vencido: Truck,
  trabajo_retrasado: Wrench,
}

const PRIORIDAD_COLORS: Record<PrioridadAlerta, string> = {
  alta: 'border-negative/50 bg-negative/10 text-negative',
  media: 'border-amber/50 bg-amber/10 text-amber',
  baja: 'border-sky/50 bg-sky/10 text-sky',
}

const PRIORIDAD_BADGE: Record<PrioridadAlerta, string> = {
  alta: 'bg-negative/20 text-negative',
  media: 'bg-amber/20 text-amber',
  baja: 'bg-sky/20 text-sky',
}

export function CentroAlertas() {
  const [abierto, setAbierto] = useState(false)
  const [alertas, setAlertas] = useState<AlertasOut | null>(null)
  const [cargando, setCargando] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)
  const botonRef = useRef<HTMLButtonElement>(null)

  const cargar = async () => {
    setCargando(true)
    try {
      const data = await obtenerAlertas()
      setAlertas(data)
    } catch (err) {
      console.error(err)
    } finally {
      setCargando(false)
    }
  }

  useEffect(() => {
    cargar()
    const interval = setInterval(cargar, 5 * 60 * 1000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        if (botonRef.current && !botonRef.current.contains(event.target as Node)) {
          setAbierto(false)
        }
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const totalNoLeidas = alertas?.no_leidas ?? 0

  return (
    <>
      <button
        ref={botonRef}
        type="button"
        onClick={() => setAbierto(!abierto)}
        className="relative flex h-9 w-9 items-center justify-center rounded-panel text-faint transition hover:bg-white/[0.04] hover:text-foreground"
        aria-label={`Alertas${totalNoLeidas > 0 ? ` (${totalNoLeidas} nuevas)` : ''}`}
        aria-expanded={abierto}
        aria-haspopup="dialog"
      >
        <Bell className="h-5 w-5" strokeWidth={2} />
        {totalNoLeidas > 0 && (
          <span className="absolute -top-0.5 -right-0.5 flex h-5 w-5 items-center justify-center rounded-full bg-negative text-[9px] font-bold text-white animate-pulse">
            {totalNoLeidas > 9 ? '9+' : totalNoLeidas}
          </span>
        )}
      </button>

      {abierto && createPortal(
        <div
          ref={dropdownRef}
          className="fixed right-4 top-full z-50 mt-2 w-96 max-h-[60vh] animate-[fundido-entrada_160ms_ease-out]"
          role="dialog"
          aria-label="Centro de alertas"
        >
          <div className="flex flex-col rounded-panel border border-line bg-panel shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
              <div className="flex items-center gap-2">
                <Bell className="h-5 w-5 text-sky-400" />
                <h3 className="text-[13px] font-semibold">Centro de alertas</h3>
                {totalNoLeidas > 0 && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-negative/20 text-negative">
                    {totalNoLeidas} nueva{totalNoLeidas !== 1 ? 's' : ''}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-1">
                <Boton
                  variante="secundario"
                  onClick={cargar}
                  disabled={cargando}
                >
                  {cargando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : 'Actualizar'}
                </Boton>
                <button
                  onClick={() => setAbierto(false)}
                  className="p-1.5 rounded hover:bg-white/[0.04] text-faint transition"
                  aria-label="Cerrar"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto max-h-[50vh] p-3 space-y-2">
              {cargando && !alertas ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-muted" />
                </div>
              ) : !alertas || alertas.alertas.length === 0 ? (
                <div className="text-center py-8 text-faint">
                  <Bell className="h-10 w-10 mx-auto mb-2 text-muted" />
                  <p>No hay alertas activas</p>
                  <p className="text-[11px] mt-1">El taller está tranquilo 🎉</p>
                </div>
              ) : (
                alertas.alertas.map((alerta, i) => (
                  <AlertaItem key={i} alerta={alerta} />
                ))
              )}
            </div>

            <div className="border-t border-line px-4 py-3 text-[11px] text-faint text-center">
              Actualizado: {alertas ? new Date(alertas.actualizado_en).toLocaleString() : '—'}
            </div>
          </div>
        </div>,
        document.body,
      )}
    </>
  )
}

function AlertaItem({ alerta }: { alerta: AlertaItem }) {
  const Icono = ICONOS_ALERTA[alerta.tipo] || AlertTriangle
  const prioridadColor = PRIORIDAD_COLORS[alerta.prioridad]
  const badgeColor = PRIORIDAD_BADGE[alerta.prioridad]

  return (
    <div
      className={`relative p-3 rounded-panel border transition hover:bg-white/[0.02] ${prioridadColor}`}
      style={{ borderLeftWidth: '3px' }}
    >
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 mt-0.5">
          <Icono className="h-5 w-5" strokeWidth={2} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <p className="text-[12px] font-medium truncate">{alerta.titulo}</p>
            <span className={`px-1.5 py-0.5 rounded text-[9px] font-semibold ${badgeColor}`}>
              {alerta.prioridad.toUpperCase()}
            </span>
          </div>
          <p className="mt-1 text-[11px] text-muted leading-5">{alerta.descripcion}</p>
          <div className="mt-2 flex items-center gap-3 text-[10px] text-faint">
            <span>{formatearFechaCorta(alerta.fecha.slice(0, 10))} {new Date(alerta.fecha).toLocaleTimeString()}</span>
            <span className="px-1.5 py-0.5 rounded bg-white/[0.03] font-mono">{alerta.entidad_tipo} #{alerta.entidad_id}</span>
          </div>
        </div>
      </div>
      {alerta.url && (
        <a
          href={alerta.url}
          className="absolute inset-0"
          aria-label={`Ir a ${alerta.titulo}`}
        />
      )}
    </div>
  )
}