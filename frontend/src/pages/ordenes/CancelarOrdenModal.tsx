import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { AlertTriangle, Ban, LoaderCircle, X } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { mensajeDeError } from '../../services/errores'
import { cancelarOrden } from '../../services/ordenes'

interface Props {
  ordenId: number
  onCerrar: () => void
  onCancelada: () => void
}

/** Cancelación administrativa con motivo obligatorio; nunca borra la orden. */
export function CancelarOrdenModal({ ordenId, onCerrar, onCancelada }: Props) {
  const [motivo, setMotivo] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const folio = `ORD-${String(ordenId).padStart(4, '0')}`

  useEffect(() => {
    function alPresionarTecla(evento: KeyboardEvent) {
      if (evento.key === 'Escape' && !guardando) onCerrar()
    }

    document.addEventListener('keydown', alPresionarTecla)
    const overflowPrevio = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', alPresionarTecla)
      document.body.style.overflow = overflowPrevio
    }
  }, [guardando, onCerrar])

  async function alConfirmar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const motivoLimpio = motivo.trim()
    if (motivoLimpio.length < 3) {
      setError('Escribe un motivo de al menos 3 caracteres.')
      return
    }

    setGuardando(true)
    setError(null)
    try {
      await cancelarOrden(ordenId, motivoLimpio)
      onCancelada()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo cancelar la orden.'))
      setGuardando(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center p-0 sm:items-center sm:p-6">
      <button
        type="button"
        aria-label="Cerrar cancelación de orden"
        onClick={onCerrar}
        disabled={guardando}
        className="absolute inset-0 h-full w-full cursor-default bg-black/70 backdrop-blur-[2px] animate-[fundido-entrada_160ms_ease-out] disabled:cursor-not-allowed"
      />

      <form
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="titulo-cancelar-orden"
        aria-describedby="descripcion-cancelar-orden"
        onSubmit={alConfirmar}
        className="relative flex w-full max-w-lg flex-col overflow-hidden rounded-t-panel border border-line bg-panel shadow-2xl animate-[panel-entrada_180ms_ease-out] sm:rounded-panel"
      >
        <header className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div>
            <p className="text-[10px] font-medium tracking-[0.16em] text-faint uppercase">
              Cancelar orden de servicio
            </p>
            <h2 id="titulo-cancelar-orden" className="mt-1 text-[18px] font-semibold text-foreground">
              {folio}
            </h2>
          </div>
          <button
            type="button"
            onClick={onCerrar}
            disabled={guardando}
            aria-label="Cerrar"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-panel text-faint transition hover:bg-white/[0.04] hover:text-foreground disabled:opacity-40"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="space-y-4 px-5 py-5">
          <div
            id="descripcion-cancelar-orden"
            className="flex items-start gap-2 rounded-panel border border-amber-400/25 bg-amber-400/5 px-3.5 py-3 text-[11px] leading-5 text-amber-100"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>
              La orden pasará a <strong>Cancelado</strong>. No se eliminará ningún
              registro: el motivo, la etapa anterior y el usuario quedarán en la
              bitácora. Esta acción no se puede deshacer desde la interfaz.
            </p>
          </div>

          <CampoAreaTexto
            id="motivo-cancelacion-orden"
            etiqueta="Motivo de la cancelación *"
            value={motivo}
            onChange={(evento) => setMotivo(evento.target.value)}
            rows={4}
            minLength={3}
            maxLength={2000}
            required
            autoFocus
            disabled={guardando}
            placeholder="Ej. El cliente canceló el servicio por cambio de planes."
          />

          {error && (
            <div
              role="alert"
              className="rounded-panel border border-negative/30 bg-negative/10 px-3.5 py-3 text-[12px] leading-5 text-negative"
            >
              {error}
            </div>
          )}
        </div>

        <footer className="flex flex-col-reverse gap-2 border-t border-line px-5 py-4 sm:flex-row sm:justify-end">
          <Boton variante="secundario" onClick={onCerrar} disabled={guardando} type="button">
            Volver
          </Boton>
          <Boton variante="peligro" disabled={guardando} type="submit">
            {guardando ? (
              <LoaderCircle className="h-4 w-4 animate-spin" />
            ) : (
              <Ban className="h-4 w-4" />
            )}
            {guardando ? 'Cancelando…' : 'Confirmar cancelación'}
          </Boton>
        </footer>
      </form>
    </div>
  )
}
