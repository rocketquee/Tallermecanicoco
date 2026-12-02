import { useState } from 'react'
import type { FormEvent } from 'react'
import { LoaderCircle, X } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { mensajeDeError } from '../../services/errores'
import { cancelarFactura } from '../../services/facturacion'
import type { Factura } from '../../types/facturacion'

interface Props {
  factura: Factura
  onCerrar: () => void
  onCancelada: () => void
}

export function CancelarFacturaModal({ factura, onCerrar, onCancelada }: Props) {
  const [motivo, setMotivo] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function confirmar(evento: FormEvent) {
    evento.preventDefault()
    if (motivo.trim().length < 3) {
      setError('Escribe un motivo de al menos 3 caracteres.')
      return
    }
    setGuardando(true)
    setError(null)
    try {
      await cancelarFactura(factura.id, motivo.trim())
      onCancelada()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo cancelar la factura.'))
      setGuardando(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-[2px]">
      <form
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="titulo-cancelar-factura"
        onSubmit={confirmar}
        className="w-full max-w-lg overflow-hidden rounded-panel border border-line bg-panel shadow-2xl"
      >
        <header className="flex items-center justify-between border-b border-line px-5 py-4">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-faint">Cancelar comprobante</p>
            <h2 id="titulo-cancelar-factura" className="mt-1 text-lg font-semibold">
              {factura.numero_factura ?? `Factura #${factura.id}`}
            </h2>
          </div>
          <button type="button" onClick={onCerrar} disabled={guardando} aria-label="Cerrar" className="text-faint hover:text-foreground">
            <X className="h-5 w-5" />
          </button>
        </header>
        <div className="space-y-4 px-5 py-5">
          <p className="text-[12px] leading-5 text-muted">
            El comprobante quedará como <strong>Cancelada</strong>, pero se conservará su snapshot y la orden continuará entregada.
          </p>
          <CampoAreaTexto
            id="motivo-cancelar-factura"
            etiqueta="Motivo de cancelación *"
            value={motivo}
            onChange={(evento) => setMotivo(evento.target.value)}
            rows={4}
            minLength={3}
            maxLength={2000}
            required
            autoFocus
          />
          {error && <p role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">{error}</p>}
        </div>
        <footer className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <Boton variante="secundario" onClick={onCerrar} disabled={guardando}>Volver</Boton>
          <Boton variante="peligro" type="submit" disabled={guardando}>
            {guardando && <LoaderCircle className="h-4 w-4 animate-spin" />}
            {guardando ? 'Cancelando…' : 'Confirmar cancelación'}
          </Boton>
        </footer>
      </form>
    </div>
  )
}
