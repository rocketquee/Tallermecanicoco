import { useState } from 'react'
import type { FormEvent } from 'react'
import { Pencil, Plus } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { EstadoTabla } from '../../components/ui/EstadoTabla'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { mensajeDeError } from '../../services/errores'
import { actualizarMecanico, crearMecanico } from '../../services/mecanicos'
import type { Mecanico } from '../../types/mecanicos'

interface Props {
  datos: Mecanico[]
  cargando: boolean
  onGuardado: (mensaje: string) => void
}

export function MecanicosAdmin({ datos, cargando, onGuardado }: Props) {
  const [editando, setEditando] = useState<Mecanico | null>(null)
  const [nombre, setNombre] = useState('')
  const [especialidad, setEspecialidad] = useState('')
  const [telefono, setTelefono] = useState('')
  const [correo, setCorreo] = useState('')
  const [mostrarFormulario, setMostrarFormulario] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function limpiar() {
    setEditando(null)
    setNombre('')
    setEspecialidad('')
    setTelefono('')
    setCorreo('')
    setMostrarFormulario(false)
    setError(null)
  }

  function editar(mecanico: Mecanico) {
    setEditando(mecanico)
    setNombre(mecanico.nombre)
    setEspecialidad(mecanico.especialidad ?? '')
    setTelefono(mecanico.telefono ?? '')
    setCorreo(mecanico.correo ?? '')
    setMostrarFormulario(true)
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    const payload = {
      nombre: nombre.trim(),
      especialidad: especialidad.trim() || null,
      telefono: telefono.trim() || null,
      correo: correo.trim() || null,
    }
    try {
      if (editando) await actualizarMecanico(editando.id, payload)
      else await crearMecanico(payload)
      onGuardado(editando ? `${payload.nombre} actualizado.` : `${payload.nombre} registrado.`)
      limpiar()
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo guardar el mecánico.'))
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Panel>
      <PanelCabecera
        titulo="Mecánicos"
        descripcion="Personal disponible para asignación de órdenes."
        extra={<Boton onClick={() => { limpiar(); setMostrarFormulario(true) }}><Plus className="h-3.5 w-3.5" />Nuevo mecánico</Boton>}
      />
      {mostrarFormulario && (
        <form onSubmit={guardar} className="grid gap-3 border-b border-line px-5 py-4 md:grid-cols-4">
          <CampoTexto id="mec-nombre" etiqueta="Nombre *" value={nombre} onChange={(e) => setNombre(e.target.value)} minLength={3} maxLength={150} required />
          <CampoTexto id="mec-especialidad" etiqueta="Especialidad" value={especialidad} onChange={(e) => setEspecialidad(e.target.value)} maxLength={100} />
          <CampoTexto id="mec-telefono" etiqueta="Teléfono" value={telefono} onChange={(e) => setTelefono(e.target.value)} maxLength={20} />
          <CampoTexto id="mec-correo" etiqueta="Correo" type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} maxLength={150} />
          {error && <p role="alert" className="text-[12px] text-negative md:col-span-4">{error}</p>}
          <div className="flex gap-2 md:col-span-4"><Boton type="submit" disabled={guardando}>{guardando ? 'Guardando…' : 'Guardar'}</Boton><Boton variante="secundario" onClick={limpiar}>Cancelar</Boton></div>
        </form>
      )}
      <EstadoTabla cargando={cargando} error={null} vacio={datos.length === 0} tituloVacio="Sin mecánicos">
        <table className="w-full text-left text-[12px]">
          <thead className="bg-white/[0.02] text-[10px] uppercase text-faint"><tr><th className="px-5 py-3">Nombre</th><th className="px-4 py-3">Especialidad</th><th className="px-4 py-3">Contacto</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3 text-right">Acciones</th></tr></thead>
          <tbody className="divide-y divide-line">
            {datos.map((mecanico) => (
              <tr key={mecanico.id}>
                <td className="px-5 py-3 font-medium">{mecanico.nombre}</td>
                <td className="px-4 py-3 text-muted">{mecanico.especialidad ?? 'General'}</td>
                <td className="px-4 py-3 text-muted">{mecanico.correo ?? mecanico.telefono ?? '—'}</td>
                <td className="px-4 py-3">{mecanico.activo ? 'Activo' : 'Inactivo'}</td>
                <td className="px-4 py-3 text-right"><div className="flex justify-end gap-2"><Boton variante="secundario" onClick={() => editar(mecanico)}><Pencil className="h-3.5 w-3.5" />Editar</Boton><Boton variante="peligro" onClick={async () => { await actualizarMecanico(mecanico.id, { activo: !mecanico.activo }); onGuardado(`${mecanico.nombre} ${mecanico.activo ? 'desactivado' : 'reactivado'}.`) }}>{mecanico.activo ? 'Desactivar' : 'Reactivar'}</Boton></div></td>
              </tr>
            ))}
          </tbody>
        </table>
      </EstadoTabla>
    </Panel>
  )
}
