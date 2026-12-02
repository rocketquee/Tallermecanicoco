import { useState } from 'react'
import type { FormEvent } from 'react'
import { Pencil, Plus } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { EstadoTabla } from '../../components/ui/EstadoTabla'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { formatearMoneda } from '../../lib/formato'
import { mensajeDeError } from '../../services/errores'
import { actualizarServicio, crearServicio } from '../../services/servicios'
import type { ServicioAdmin } from '../../types/servicios'

interface Props {
  datos: ServicioAdmin[]
  cargando: boolean
  onGuardado: (mensaje: string) => void
}

export function ServiciosAdmin({ datos, cargando, onGuardado }: Props) {
  const [editando, setEditando] = useState<ServicioAdmin | null>(null)
  const [nombre, setNombre] = useState('')
  const [precio, setPrecio] = useState('0')
  const [duracion, setDuracion] = useState('')
  const [claveProd, setClaveProd] = useState('')
  const [claveUnidad, setClaveUnidad] = useState('')
  const [mostrar, setMostrar] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function limpiar() {
    setEditando(null)
    setNombre('')
    setPrecio('0')
    setDuracion('')
    setClaveProd('')
    setClaveUnidad('')
    setMostrar(false)
    setError(null)
  }

  function editar(servicio: ServicioAdmin) {
    setEditando(servicio)
    setNombre(servicio.nombre)
    setPrecio(servicio.precio_mano_obra)
    setDuracion(servicio.duracion_estimada_horas ?? '')
    setClaveProd(servicio.clave_prod_serv ?? '')
    setClaveUnidad(servicio.clave_unidad ?? '')
    setMostrar(true)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    const payload = {
      nombre: nombre.trim(),
      precio_mano_obra: Number(precio),
      duracion_estimada_horas: duracion ? Number(duracion) : null,
      clave_prod_serv: claveProd.trim() || null,
      clave_unidad: claveUnidad.trim() || null,
    }
    try {
      if (editando) await actualizarServicio(editando.id, payload)
      else await crearServicio(payload)
      onGuardado(`${payload.nombre} guardado correctamente.`)
      limpiar()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo guardar el servicio.'))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Panel>
      <PanelCabecera titulo="Servicios y claves SAT" descripcion="Precios administrativos y datos usados por el modo CFDI real." extra={<Boton onClick={() => { limpiar(); setMostrar(true) }}><Plus className="h-3.5 w-3.5" />Nuevo servicio</Boton>} />
      {mostrar && (
        <form onSubmit={guardar} className="grid gap-3 border-b border-line px-5 py-4 md:grid-cols-5">
          <CampoTexto id="serv-nombre" etiqueta="Nombre *" value={nombre} onChange={(e) => setNombre(e.target.value)} minLength={3} maxLength={150} required />
          <CampoTexto id="serv-precio" etiqueta="Precio MXN *" type="number" min={0} step="0.01" value={precio} onChange={(e) => setPrecio(e.target.value)} required />
          <CampoTexto id="serv-duracion" etiqueta="Horas estimadas" type="number" min={0} step="0.1" value={duracion} onChange={(e) => setDuracion(e.target.value)} />
          <CampoTexto id="serv-clave" etiqueta="Clave producto SAT" value={claveProd} onChange={(e) => setClaveProd(e.target.value)} maxLength={8} placeholder="80101500" />
          <CampoTexto id="serv-unidad" etiqueta="Clave unidad SAT" value={claveUnidad} onChange={(e) => setClaveUnidad(e.target.value)} maxLength={3} placeholder="E48" />
          {error && <p role="alert" className="text-[12px] text-negative md:col-span-5">{error}</p>}
          <div className="flex gap-2 md:col-span-5"><Boton type="submit" disabled={guardando}>{guardando ? 'Guardando…' : 'Guardar'}</Boton><Boton variante="secundario" onClick={limpiar}>Cancelar</Boton></div>
        </form>
      )}
      <EstadoTabla cargando={cargando} error={null} vacio={datos.length === 0} tituloVacio="Sin servicios">
        <div className="overflow-x-auto"><table className="w-full min-w-[750px] text-left text-[12px]">
          <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Servicio</th><th className="px-4 py-3 text-right">Precio</th><th className="px-4 py-3">Clave SAT</th><th className="px-4 py-3">Unidad</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3 text-right">Acciones</th></tr></thead>
          <tbody className="divide-y divide-line">
            {datos.map((servicio) => (
              <tr key={servicio.id}>
                <td className="px-5 py-3 font-medium">{servicio.nombre}</td>
                <td className="px-4 py-3 text-right tabular-nums">{formatearMoneda(Number(servicio.precio_mano_obra))}</td>
                <td className="px-4 py-3 text-muted">{servicio.clave_prod_serv ?? '—'}</td>
                <td className="px-4 py-3 text-muted">{servicio.clave_unidad ?? '—'}</td>
                <td className="px-4 py-3">{servicio.activo ? 'Activo' : 'Inactivo'}</td>
                <td className="px-4 py-3 text-right"><div className="flex justify-end gap-2"><Boton variante="secundario" onClick={() => editar(servicio)}><Pencil className="h-3.5 w-3.5" />Editar</Boton><Boton variante="peligro" onClick={async () => { await actualizarServicio(servicio.id, { activo: !servicio.activo }); onGuardado(`${servicio.nombre} ${servicio.activo ? 'desactivado' : 'reactivado'}.`) }}>{servicio.activo ? 'Desactivar' : 'Reactivar'}</Boton></div></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </EstadoTabla>
    </Panel>
  )
}
