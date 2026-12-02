import { useState } from 'react'
import type { FormEvent } from 'react'
import { Pencil, Plus } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { EstadoTabla } from '../../components/ui/EstadoTabla'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { formatearFechaCorta } from '../../lib/formato'
import { mensajeDeError } from '../../services/errores'
import { actualizarPoliza, crearPoliza } from '../../services/polizas'
import type { Poliza } from '../../types/polizas'

interface Props {
  datos: Poliza[]
  cargando: boolean
  onGuardado: (mensaje: string) => void
}

export function PolizasAdmin({ datos, cargando, onGuardado }: Props) {
  const [editando, setEditando] = useState<Poliza | null>(null)
  const [vehiculoId, setVehiculoId] = useState('')
  const [aseguradora, setAseguradora] = useState('')
  const [numero, setNumero] = useState('')
  const [inicio, setInicio] = useState('')
  const [fin, setFin] = useState('')
  const [cobertura, setCobertura] = useState('')
  const [mostrar, setMostrar] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function limpiar() {
    setEditando(null)
    setVehiculoId('')
    setAseguradora('')
    setNumero('')
    setInicio('')
    setFin('')
    setCobertura('')
    setMostrar(false)
    setError(null)
  }

  function editar(poliza: Poliza) {
    setEditando(poliza)
    setVehiculoId(String(poliza.vehiculo_id))
    setAseguradora(poliza.aseguradora)
    setNumero(poliza.numero_poliza)
    setInicio(poliza.vigencia_inicio)
    setFin(poliza.vigencia_fin)
    setCobertura(poliza.cobertura ?? '')
    setMostrar(true)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    const payload = {
      vehiculo_id: Number(vehiculoId),
      aseguradora: aseguradora.trim(),
      numero_poliza: numero.trim(),
      vigencia_inicio: inicio,
      vigencia_fin: fin,
      cobertura: cobertura.trim() || null,
    }
    try {
      if (editando) await actualizarPoliza(editando.id, payload)
      else await crearPoliza(payload)
      onGuardado(`Póliza ${payload.numero_poliza} guardada.`)
      limpiar()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo guardar la póliza.'))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Panel>
      <PanelCabecera titulo="Pólizas de seguro" descripcion="Vigencias y cobertura por vehículo; alimentan las alertas de 30 días." extra={<Boton onClick={() => { limpiar(); setMostrar(true) }}><Plus className="h-3.5 w-3.5" />Nueva póliza</Boton>} />
      {mostrar && (
        <form onSubmit={guardar} className="grid gap-3 border-b border-line px-5 py-4 md:grid-cols-3">
          <CampoTexto id="pol-vehiculo" etiqueta="ID del vehículo *" type="number" min={1} value={vehiculoId} onChange={(e) => setVehiculoId(e.target.value)} required />
          <CampoTexto id="pol-aseguradora" etiqueta="Aseguradora *" value={aseguradora} onChange={(e) => setAseguradora(e.target.value)} minLength={2} maxLength={100} required />
          <CampoTexto id="pol-numero" etiqueta="Número de póliza *" value={numero} onChange={(e) => setNumero(e.target.value)} minLength={2} maxLength={50} required />
          <CampoTexto id="pol-inicio" etiqueta="Vigencia inicial *" type="date" value={inicio} onChange={(e) => setInicio(e.target.value)} required />
          <CampoTexto id="pol-fin" etiqueta="Vigencia final *" type="date" value={fin} onChange={(e) => setFin(e.target.value)} required />
          <CampoTexto id="pol-cobertura" etiqueta="Cobertura" value={cobertura} onChange={(e) => setCobertura(e.target.value)} />
          {error && <p role="alert" className="text-[12px] text-negative md:col-span-3">{error}</p>}
          <div className="flex gap-2 md:col-span-3"><Boton type="submit" disabled={guardando}>{guardando ? 'Guardando…' : 'Guardar'}</Boton><Boton variante="secundario" onClick={limpiar}>Cancelar</Boton></div>
        </form>
      )}
      <EstadoTabla cargando={cargando} error={null} vacio={datos.length === 0} tituloVacio="Sin pólizas">
        <div className="overflow-x-auto"><table className="w-full min-w-[750px] text-left text-[12px]">
          <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Póliza</th><th className="px-4 py-3">Vehículo</th><th className="px-4 py-3">Aseguradora</th><th className="px-4 py-3">Vigencia</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3 text-right">Acciones</th></tr></thead>
          <tbody className="divide-y divide-line">
            {datos.map((poliza) => (
              <tr key={poliza.id}>
                <td className="px-5 py-3 font-medium">{poliza.numero_poliza}</td>
                <td className="px-4 py-3 font-mono">{poliza.vehiculo_placas}</td>
                <td className="px-4 py-3 text-muted">{poliza.aseguradora}</td>
                <td className="px-4 py-3 text-muted">{formatearFechaCorta(poliza.vigencia_inicio)} → {formatearFechaCorta(poliza.vigencia_fin)}</td>
                <td className="px-4 py-3">{poliza.activo ? 'Activa' : 'Inactiva'}</td>
                <td className="px-4 py-3 text-right"><div className="flex justify-end gap-2"><Boton variante="secundario" onClick={() => editar(poliza)}><Pencil className="h-3.5 w-3.5" />Editar</Boton><Boton variante="peligro" onClick={async () => { await actualizarPoliza(poliza.id, { activo: !poliza.activo }); onGuardado(`Póliza ${poliza.numero_poliza} ${poliza.activo ? 'desactivada' : 'reactivada'}.`) }}>{poliza.activo ? 'Desactivar' : 'Reactivar'}</Boton></div></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </EstadoTabla>
    </Panel>
  )
}
