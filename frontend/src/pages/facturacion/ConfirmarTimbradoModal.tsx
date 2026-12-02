import { useState } from 'react'
import type { FormEvent } from 'react'
import { LoaderCircle, X } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { mensajeDeError } from '../../services/errores'
import { confirmarTimbradoFactura } from '../../services/facturacion'
import type { Factura } from '../../types/facturacion'

interface Props {
  factura: Factura
  onCerrar: () => void
  onConfirmado: () => void
}

/** Captura la respuesta de un PAC externo sin alterar los conceptos originales. */
export function ConfirmarTimbradoModal({ factura, onCerrar, onConfirmado }: Props) {
  const [numero, setNumero] = useState(factura.numero_factura ?? '')
  const [uuid, setUuid] = useState('')
  const [fecha, setFecha] = useState('')
  const [rfcPac, setRfcPac] = useState('')
  const [certificado, setCertificado] = useState('')
  const [selloCfdi, setSelloCfdi] = useState('')
  const [selloSat, setSelloSat] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function confirmar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      await confirmarTimbradoFactura(factura.id, {
        numero_factura: numero.trim(),
        uuid_cfdi: uuid.trim(),
        fecha_timbrado: new Date(fecha).toISOString(),
        rfc_pac: rfcPac.trim().toUpperCase(),
        no_certificado_sat: certificado.trim(),
        sello_cfdi: selloCfdi.trim(),
        sello_sat: selloSat.trim(),
      })
      onConfirmado()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo registrar el timbre del PAC.'))
      setGuardando(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-[2px]">
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-timbrado"
        onSubmit={confirmar}
        className="flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden rounded-panel border border-line bg-panel shadow-2xl"
      >
        <header className="flex items-center justify-between border-b border-line px-5 py-4">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-faint">Respuesta del PAC</p>
            <h2 id="titulo-timbrado" className="mt-1 text-lg font-semibold">Registrar timbre externo</h2>
          </div>
          <button type="button" onClick={onCerrar} disabled={guardando} aria-label="Cerrar" className="text-faint hover:text-foreground"><X className="h-5 w-5" /></button>
        </header>
        <div className="grid flex-1 gap-4 overflow-y-auto px-5 py-5 sm:grid-cols-2">
          <p className="text-[12px] leading-5 text-muted sm:col-span-2">
            Captura exactamente los datos devueltos por el PAC. Solo se actualiza el estado y el TimbreFiscalDigital; conceptos e importes no se modifican.
          </p>
          <CampoTexto id="numero-timbrado" etiqueta="Número de factura *" value={numero} onChange={(e) => setNumero(e.target.value)} maxLength={50} required />
          <CampoTexto id="fecha-timbrado" etiqueta="Fecha del timbre *" type="datetime-local" value={fecha} onChange={(e) => setFecha(e.target.value)} required />
          <div className="sm:col-span-2"><CampoTexto id="uuid-timbrado" etiqueta="UUID del CFDI *" value={uuid} onChange={(e) => setUuid(e.target.value)} placeholder="123e4567-e89b-12d3-a456-426614174000" required /></div>
          <CampoTexto id="rfc-pac" etiqueta="RFC del PAC *" value={rfcPac} onChange={(e) => setRfcPac(e.target.value)} minLength={12} maxLength={13} required />
          <CampoTexto id="certificado-pac" etiqueta="No. certificado SAT *" value={certificado} onChange={(e) => setCertificado(e.target.value)} maxLength={40} required />
          <div className="sm:col-span-2"><CampoAreaTexto id="sello-cfdi" etiqueta="Sello del comprobante *" value={selloCfdi} onChange={(e) => setSelloCfdi(e.target.value)} rows={3} required /></div>
          <div className="sm:col-span-2"><CampoAreaTexto id="sello-sat" etiqueta="Sello del SAT *" value={selloSat} onChange={(e) => setSelloSat(e.target.value)} rows={3} required /></div>
          {error && <p role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative sm:col-span-2">{error}</p>}
        </div>
        <footer className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <Boton variante="secundario" onClick={onCerrar} disabled={guardando}>Volver</Boton>
          <Boton type="submit" disabled={guardando}>{guardando && <LoaderCircle className="h-4 w-4 animate-spin" />}{guardando ? 'Registrando…' : 'Registrar timbre'}</Boton>
        </footer>
      </form>
    </div>
  )
}
