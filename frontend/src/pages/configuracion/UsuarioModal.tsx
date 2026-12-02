import { useState } from 'react'
import type { FormEvent } from 'react'
import { LoaderCircle, X } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { mensajeDeError } from '../../services/errores'
import { actualizarUsuario, crearUsuario } from '../../services/usuarios'
import type { RolUsuario } from '../../types/auth'
import type { UsuarioSistema } from '../../types/usuarios'

interface Props {
  usuario?: UsuarioSistema
  onCerrar: () => void
  onGuardado: (mensaje: string) => void
}

export function UsuarioModal({ usuario, onCerrar, onGuardado }: Props) {
  const [nombre, setNombre] = useState(usuario?.nombre ?? '')
  const [correo, setCorreo] = useState(usuario?.correo ?? '')
  const [rol, setRol] = useState<RolUsuario>(usuario?.rol ?? 'Mecanico')
  const [mecanicoId, setMecanicoId] = useState(usuario?.mecanico_id ? String(usuario.mecanico_id) : '')
  const [password, setPassword] = useState('')
  const [activo, setActivo] = useState(usuario?.activo ?? true)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      if (usuario) {
        await actualizarUsuario(usuario.id, {
          nombre: nombre.trim(),
          correo: correo.trim(),
          rol,
          mecanico_id: rol === 'Mecanico' && mecanicoId ? Number(mecanicoId) : null,
          activo,
        })
        onGuardado(`${nombre.trim()} actualizado correctamente.`)
      } else {
        await crearUsuario({
          nombre: nombre.trim(),
          correo: correo.trim(),
          rol,
          mecanico_id: rol === 'Mecanico' && mecanicoId ? Number(mecanicoId) : null,
          password,
        })
        onGuardado(`${nombre.trim()} registrado correctamente.`)
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo guardar el usuario.'))
      setGuardando(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <form onSubmit={guardar} role="dialog" aria-modal="true" aria-labelledby="titulo-usuario" className="w-full max-w-lg rounded-panel border border-line bg-panel shadow-2xl">
        <header className="flex items-center justify-between border-b border-line px-5 py-4">
          <h2 id="titulo-usuario" className="text-[16px] font-semibold">{usuario ? 'Editar usuario' : 'Nuevo usuario'}</h2>
          <button type="button" onClick={onCerrar} disabled={guardando} aria-label="Cerrar" className="text-faint hover:text-foreground"><X className="h-5 w-5" /></button>
        </header>
        <div className="space-y-4 px-5 py-5">
          <CampoTexto id="usuario-nombre" etiqueta="Nombre completo *" value={nombre} onChange={(e) => setNombre(e.target.value)} minLength={3} maxLength={150} required />
          <CampoTexto id="usuario-correo" etiqueta="Correo *" type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} maxLength={150} required />
          <label className="block">
            <span className="mb-1.5 block text-[11px] font-medium text-muted">Rol *</span>
            <select value={rol} onChange={(e) => setRol(e.target.value as RolUsuario)} className="w-full rounded-panel border border-line bg-white/[0.02] px-3 py-2.5 text-[13px] text-foreground">
              <option value="Administrador">Administrador</option>
              <option value="Recepcion">Recepción</option>
              <option value="Mecanico">Mecánico</option>
            </select>
          </label>
          {rol === 'Mecanico' && <CampoTexto id="usuario-mecanico" etiqueta="ID del mecánico vinculado (opcional)" type="number" min={1} value={mecanicoId} onChange={(e) => setMecanicoId(e.target.value)} />}
          {!usuario && <CampoTexto id="usuario-password" etiqueta="Contraseña inicial *" type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} maxLength={128} autoComplete="new-password" required />}
          {usuario && (
            <label className="flex items-center gap-2 text-[12px] text-muted">
              <input type="checkbox" checked={activo} onChange={(e) => setActivo(e.target.checked)} className="h-4 w-4" />
              Cuenta activa
            </label>
          )}
          {error && <p role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">{error}</p>}
        </div>
        <footer className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <Boton variante="secundario" onClick={onCerrar} disabled={guardando}>Cancelar</Boton>
          <Boton type="submit" disabled={guardando}>{guardando && <LoaderCircle className="h-4 w-4 animate-spin" />}{guardando ? 'Guardando…' : 'Guardar usuario'}</Boton>
        </footer>
      </form>
    </div>
  )
}
