import { useState } from 'react'
import type { FormEvent } from 'react'
import { Pencil } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { EstadoTabla } from '../../components/ui/EstadoTabla'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { mensajeDeError } from '../../services/errores'
import { actualizarParametro } from '../../services/parametros'
import type { Parametro } from '../../types/parametros'

interface Props {
  datos: Parametro[]
  cargando: boolean
  onGuardado: (mensaje: string) => void
}

export function ParametrosAdmin({ datos, cargando, onGuardado }: Props) {
  const [editando, setEditando] = useState<Parametro | null>(null)
  const [valor, setValor] = useState('')
  const [descripcion, setDescripcion] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function editar(parametro: Parametro) {
    setEditando(parametro)
    setValor(parametro.valor)
    setDescripcion(parametro.descripcion ?? '')
    setError(null)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    if (!editando) return
    setGuardando(true)
    setError(null)
    try {
      await actualizarParametro(editando.id, { valor: valor.trim(), descripcion: descripcion.trim() || null })
      onGuardado(`${editando.clave} actualizado.`)
      setEditando(null)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo actualizar el parámetro.'))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Panel>
      <PanelCabecera titulo="Parámetros de negocio" descripcion="Umbrales que controlan reautorización y anticipos por piezas caras." />
      {editando && (
        <form onSubmit={guardar} className="grid gap-3 border-b border-line px-5 py-4 md:grid-cols-3">
          <CampoTexto id="param-valor" etiqueta={`Valor de ${editando.clave} *`} value={valor} onChange={(e) => setValor(e.target.value)} maxLength={100} required />
          <div className="md:col-span-2"><CampoTexto id="param-desc" etiqueta="Descripción" value={descripcion} onChange={(e) => setDescripcion(e.target.value)} /></div>
          {error && <p role="alert" className="text-[12px] text-negative md:col-span-3">{error}</p>}
          <div className="flex gap-2 md:col-span-3"><Boton type="submit" disabled={guardando}>{guardando ? 'Guardando…' : 'Guardar'}</Boton><Boton variante="secundario" onClick={() => setEditando(null)}>Cancelar</Boton></div>
        </form>
      )}
      <EstadoTabla cargando={cargando} error={null} vacio={datos.length === 0} tituloVacio="Sin parámetros">
        <table className="w-full text-left text-[12px]">
          <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Clave</th><th className="px-4 py-3">Valor</th><th className="px-4 py-3">Descripción</th><th className="px-4 py-3 text-right">Acción</th></tr></thead>
          <tbody className="divide-y divide-line">
            {datos.map((parametro) => (
              <tr key={parametro.id}>
                <td className="px-5 py-3 font-mono font-medium">{parametro.clave}</td>
                <td className="px-4 py-3 font-semibold tabular-nums">{parametro.valor}</td>
                <td className="px-4 py-3 text-muted">{parametro.descripcion ?? '—'}</td>
                <td className="px-4 py-3 text-right"><Boton variante="secundario" onClick={() => editar(parametro)}><Pencil className="h-3.5 w-3.5" />Editar</Boton></td>
              </tr>
            ))}
          </tbody>
        </table>
      </EstadoTabla>
    </Panel>
  )
}
