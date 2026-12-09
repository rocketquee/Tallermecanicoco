import { useCallback, useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useLocation, useSearchParams } from 'react-router-dom'
import { AlertTriangle, CheckCircle2, Download, FileText, RefreshCw, ShieldCheck } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { EstadoTabla } from '../../components/ui/EstadoTabla'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { formatearMoneda } from '../../lib/formato'
import { mensajeDeError } from '../../services/errores'
import { obtenerOrden } from '../../services/ordenes'
import { listarCobranza } from '../../services/pagos'
import {
  autorizarEntregaSaldo,
  descargarDocumentoFactura,
  descargarXmlFactura,
  facturarOrden,
  listarFacturas,
} from '../../services/facturacion'
import type { CobranzaFila } from '../../types/pagos'
import type { Factura } from '../../types/facturacion'
import { CancelarFacturaModal } from './CancelarFacturaModal'
import { ConfirmarTimbradoModal } from './ConfirmarTimbradoModal'

const ESTILOS_ESTADO = {
  Borrador: 'border-amber-400/30 bg-amber-400/10 text-amber-300',
  Timbrada: 'border-positive/30 bg-positive/10 text-positive',
  Cancelada: 'border-negative/30 bg-negative/10 text-negative',
}

export function Facturacion() {
  const location = useLocation()
  const [busqueda] = useSearchParams()
  const [facturas, setFacturas] = useState<Factura[]>([])
  const [ordenes, setOrdenes] = useState<CobranzaFila[]>([])
  const [ordenId, setOrdenId] = useState('')
  const [usoCfdi, setUsoCfdi] = useState('G03')
  const [formaPago, setFormaPago] = useState('03')
  const [metodoPago, setMetodoPago] = useState<'PUE' | 'PPD'>('PUE')
  const [aceptaDemo, setAceptaDemo] = useState(false)
  const [motivoSaldo, setMotivoSaldo] = useState('')
  const [autorizadas, setAutorizadas] = useState<Set<number>>(new Set())
  const [cancelando, setCancelando] = useState<Factura | null>(null)
  const [timbrando, setTimbrando] = useState<Factura | null>(null)
  const [cargando, setCargando] = useState(true)
  const [procesando, setProcesando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
  const [advertencia, setAdvertencia] = useState<string | null>(null)
  // Error de validación del formulario (orden + checkbox DEMO): se muestra solo
  // mientras falte alguno de los dos y desaparece en cuanto ambos están listos.
  const [errorSeleccion, setErrorSeleccion] = useState<string | null>(null)

  // Orden precargada al llegar desde "Cerrar orden y facturar" (DetalleOrden):
  // viaja en location.state.ordenId y también en ?orden_id= como respaldo.
  const estadoNav = location.state as { ordenId?: unknown } | null
  const deEstado =
    typeof estadoNav?.ordenId === 'number' && Number.isInteger(estadoNav.ordenId)
      ? estadoNav.ordenId
      : null
  const deQuery = Number(busqueda.get('orden_id'))
  const ordenIdPrecargada =
    deEstado ?? (Number.isInteger(deQuery) && deQuery > 0 ? deQuery : null)
  const precargaAplicada = useRef(false)

  const cargarTodo = useCallback(async () => {
    setCargando(true)
    setError(null)
    try {
      const [historial, listas] = await Promise.all([
        listarFacturas(),
        listarCobranza({ estado: 'Listo', limit: 100 }),
      ])
      setFacturas(historial)
      setOrdenes(listas)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo cargar la facturación.'))
    } finally {
      setCargando(false)
    }
  }, [])

  useEffect(() => { void cargarTodo() }, [cargarTodo])

  // Precarga de la orden que llega desde "Cerrar orden y facturar": si está en
  // la lista de órdenes Listo se selecciona automáticamente; si ya no está
  // (el backend la pasó a Entregado) se avisa con un mensaje de advertencia.
  useEffect(() => {
    if (precargaAplicada.current || ordenIdPrecargada === null || cargando) {
      return
    }
    precargaAplicada.current = true
    const encontrada = ordenes.find((orden) => orden.orden_id === ordenIdPrecargada)
    const etiqueta = `ORD-${String(ordenIdPrecargada).padStart(4, '0')}`
    if (encontrada) {
      setOrdenId(String(encontrada.orden_id))
      setAviso(`Orden ${etiqueta} precargada desde el cierre de orden. Revisa los datos y genera el comprobante.`)
      return
    }
    obtenerOrden(ordenIdPrecargada)
      .then((detalle) => {
        if (detalle.estado === 'Entregado') {
          setAdvertencia(
            `Esta orden (${etiqueta}) ya fue marcada como Entregada. Si necesitas facturarla, contacta al administrador.`,
          )
        } else {
          setAdvertencia(
            `La orden ${etiqueta} ya no está en estado Listo (estado actual: ${detalle.estado}).`,
          )
        }
      })
      .catch(() => {
        setAdvertencia(`No se encontró la orden ${etiqueta} precargada.`)
      })
  }, [ordenIdPrecargada, ordenes, cargando])

  const ordenSeleccionada = ordenes.find((orden) => orden.orden_id === Number(ordenId))
  const saldo = Number(ordenSeleccionada?.saldo ?? 0)
  const autorizada = autorizadas.has(Number(ordenId))

  // La alerta de "selecciona orden + confirma DEMO" solo vive mientras falte
  // la orden o el checkbox; si ambos están listos, desaparece.
  useEffect(() => {
    if (ordenSeleccionada && aceptaDemo) {
      setErrorSeleccion(null)
    }
  }, [ordenSeleccionada, aceptaDemo])

  async function autorizarSaldo() {
    if (!ordenSeleccionada || motivoSaldo.trim().length < 3) {
      setError('Escribe el motivo para autorizar la entrega con saldo.')
      return
    }
    setProcesando(true)
    setError(null)
    try {
      await autorizarEntregaSaldo(ordenSeleccionada.orden_id, motivoSaldo.trim())
      setAutorizadas((actual) => new Set(actual).add(ordenSeleccionada.orden_id))
      setAviso('Entrega con saldo autorizada. Ya puedes generar el comprobante DEMO.')
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo autorizar la entrega con saldo.'))
    } finally {
      setProcesando(false)
    }
  }

  async function generar(evento: FormEvent) {
    evento.preventDefault()
    if (!ordenSeleccionada || !aceptaDemo) {
      setErrorSeleccion('Selecciona una orden y confirma que el documento es ficticio DEMO.')
      return
    }
    setProcesando(true)
    setError(null)
    setErrorSeleccion(null)
    setAviso(null)
    try {
      const factura = await facturarOrden(ordenSeleccionada.orden_id, {
        uso_cfdi: usoCfdi,
        forma_pago: formaPago,
        metodo_pago: metodoPago,
        acepta_demo: true,
      })
      setAviso(`Comprobante ${factura.numero_factura} generado y orden entregada.`)
      setOrdenId('')
      setAceptaDemo(false)
      setMotivoSaldo('')
      await cargarTodo()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo generar el comprobante.'))
    } finally {
      setProcesando(false)
    }
  }

  async function descargar(tipo: 'xml' | 'documento', facturaId: number) {
    setError(null)
    try {
      if (tipo === 'xml') await descargarXmlFactura(facturaId)
      else await descargarDocumentoFactura(facturaId)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo descargar el documento.'))
    }
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Finanzas"
        titulo="Facturación CFDI 4.0 DEMO"
        descripcion="Genera comprobantes ficticios para desarrollo, cierra órdenes y conserva su historial. Ningún documento tiene validez fiscal."
        acciones={<Boton variante="secundario" onClick={() => void cargarTodo()} disabled={cargando}><RefreshCw className="h-3.5 w-3.5" />Actualizar</Boton>}
      />

      <div className="flex items-start gap-3 rounded-panel border border-amber-400/30 bg-amber-400/10 px-4 py-3 text-[12px] leading-5 text-amber-100">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
        <p><strong>MODO DEMO:</strong> emisor, certificado, sello y claves son ficticios. Estos archivos no deben enviarse al SAT ni usarse como facturas reales.</p>
      </div>

      {aviso && <div role="status" className="flex items-start gap-2 rounded-panel border border-positive/30 bg-positive/10 p-3 text-[12px] text-positive"><CheckCircle2 className="h-4 w-4" />{aviso}</div>}
      {advertencia && <div role="alert" className="flex items-start gap-2 rounded-panel border border-amber-400/30 bg-amber-400/10 px-4 py-3 text-[12px] leading-5 text-amber-100"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{advertencia}</div>}
      {errorSeleccion && <div role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">{errorSeleccion}</div>}
      {error && <div role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">{error}</div>}

      <Panel>
        <PanelCabecera titulo="Generar comprobante y entregar" descripcion="Solo aparecen órdenes en estado Listo. El backend valida saldo, datos fiscales y duplicados." />
        <form onSubmit={generar} className="grid gap-4 px-5 py-5 md:grid-cols-2 lg:grid-cols-4">
          <label className="block md:col-span-2">
            <span className="mb-1.5 block text-[11px] font-medium text-muted">Orden lista *</span>
            <select value={ordenId} onChange={(evento) => { setOrdenId(evento.target.value); setAdvertencia(null); setErrorSeleccion(null) }} required className="w-full rounded-panel border border-line bg-white/[0.02] px-3 py-2.5 text-[13px] text-foreground">
              <option value="">Selecciona una orden</option>
              {ordenes.map((orden) => <option key={orden.orden_id} value={orden.orden_id}>ORD-{String(orden.orden_id).padStart(4, '0')} · {orden.cliente_nombre} · Saldo {formatearMoneda(Number(orden.saldo))}</option>)}
            </select>
          </label>
          <CampoTexto id="uso-cfdi" etiqueta="Uso CFDI *" value={usoCfdi} onChange={(evento) => setUsoCfdi(evento.target.value)} maxLength={10} required />
          <CampoTexto id="forma-pago" etiqueta="Forma de pago SAT *" value={formaPago} onChange={(evento) => setFormaPago(evento.target.value)} maxLength={10} required />
          <label className="block">
            <span className="mb-1.5 block text-[11px] font-medium text-muted">Método de pago *</span>
            <select value={metodoPago} onChange={(evento) => setMetodoPago(evento.target.value as 'PUE' | 'PPD')} className="w-full rounded-panel border border-line bg-white/[0.02] px-3 py-2.5 text-[13px] text-foreground"><option value="PUE">PUE</option><option value="PPD">PPD</option></select>
          </label>

          {ordenSeleccionada && saldo > 0 && !autorizada && (
            <div className="md:col-span-2 lg:col-span-3">
              <CampoTexto id="motivo-saldo" etiqueta="Motivo para autorizar entrega con saldo *" value={motivoSaldo} onChange={(evento) => setMotivoSaldo(evento.target.value)} maxLength={500} placeholder="Justificación del Administrador" />
            </div>
          )}
          {ordenSeleccionada && saldo > 0 && !autorizada && (
            <div className="flex items-end"><Boton variante="secundario" onClick={() => void autorizarSaldo()} disabled={procesando}><ShieldCheck className="h-4 w-4" />Autorizar saldo</Boton></div>
          )}
          {autorizada && <p className="self-center text-[12px] text-positive md:col-span-2">✓ Entrega con saldo autorizada</p>}

          <label className="flex items-center gap-2 text-[11px] text-muted md:col-span-2 lg:col-span-3">
            <input type="checkbox" checked={aceptaDemo} onChange={(evento) => setAceptaDemo(evento.target.checked)} className="h-4 w-4" />
            Confirmo que el documento es ficticio DEMO y no tiene validez fiscal.
          </label>
          {/* Se habilita cuando hay orden seleccionada y el checkbox DEMO está
              marcado (salvo que haya saldo pendiente sin autorización). */}
          <div className="flex items-end justify-end"><Boton type="submit" disabled={procesando || !ordenSeleccionada || (saldo > 0 && !autorizada)}><FileText className="h-4 w-4" />{procesando ? 'Generando…' : 'Generar DEMO y entregar'}</Boton></div>
        </form>
      </Panel>

      <Panel>
        <PanelCabecera titulo="Historial de comprobantes" descripcion="Descarga XML o HTML imprimible. La cancelación conserva el snapshot y registra usuario y motivo." />
        <EstadoTabla cargando={cargando} error={null} vacio={facturas.length === 0} tituloVacio="No hay comprobantes" detalleVacio="Las facturas DEMO generadas aparecerán aquí.">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-[12px]">
              <thead className="bg-white/[0.02] text-[10px] uppercase tracking-wider text-faint"><tr><th className="px-5 py-3">Comprobante</th><th className="px-4 py-3">Orden</th><th className="px-4 py-3 text-right">Total</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3 text-right">Acciones</th></tr></thead>
              <tbody className="divide-y divide-line">
                {facturas.map((factura) => (
                  <tr key={factura.id}>
                    <td className="px-5 py-4 font-medium">{factura.numero_factura ?? `#${factura.id}`}<p className="mt-1 text-[10px] font-normal text-faint">{factura.uso_cfdi} · {factura.metodo_pago}</p></td>
                    <td className="px-4 py-4">ORD-{String(factura.orden_id).padStart(4, '0')}</td>
                    <td className="px-4 py-4 text-right tabular-nums">{formatearMoneda(Number(factura.total))}</td>
                    <td className="px-4 py-4"><span className={`rounded-full border px-2 py-1 text-[10px] ${ESTILOS_ESTADO[factura.estado]}`}>{factura.estado}</span>{factura.motivo_cancelacion && <p className="mt-1 max-w-52 truncate text-[10px] text-faint" title={factura.motivo_cancelacion}>{factura.motivo_cancelacion}</p>}</td>
                    <td className="px-4 py-4"><div className="flex justify-end gap-2"><Boton variante="secundario" onClick={() => void descargar('documento', factura.id)} title="Descargar HTML"><Download className="h-3.5 w-3.5" />HTML</Boton><Boton variante="secundario" onClick={() => void descargar('xml', factura.id)} title="Descargar XML"><Download className="h-3.5 w-3.5" />XML</Boton>{factura.estado === 'Borrador' && <Boton variante="secundario" onClick={() => setTimbrando(factura)}>Registrar timbre</Boton>}{factura.estado !== 'Cancelada' && <Boton variante="peligro" onClick={() => setCancelando(factura)}>Cancelar</Boton>}</div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </EstadoTabla>
      </Panel>

      {cancelando && <CancelarFacturaModal factura={cancelando} onCerrar={() => setCancelando(null)} onCancelada={() => { setCancelando(null); setAviso('Comprobante cancelado; su historial se conserva.'); void cargarTodo() }} />}
      {timbrando && <ConfirmarTimbradoModal factura={timbrando} onCerrar={() => setTimbrando(null)} onConfirmado={() => { setTimbrando(null); setAviso('Timbre del PAC registrado en el comprobante.'); void cargarTodo() }} />}
    </div>
  )
}
