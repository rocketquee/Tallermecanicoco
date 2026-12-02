import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { LoaderCircle, Users, X } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { mensajeDeError } from '../../services/errores'
import { listarMecanicos } from '../../services/mecanicos'
import { actualizarOrden } from '../../services/ordenes'
import type { Mecanico } from '../../types/mecanicos'
import type { OrdenDetalle } from '../../types/ordenes'

interface Props {
  orden: OrdenDetalle
  onCerrar: () => void
  onGuardada: (orden: OrdenDetalle) => void
}

export function EditarOrdenModal({ orden, onCerrar, onGuardada }: Props) {
  const [falla, setFalla] = useState(orden.falla_reportada ?? '')
  const [seleccionados, setSeleccionados] = useState<number[]>(
    orden.mecanicos_participantes.length > 0
      ? orden.mecanicos_participantes.map((mecanico) => mecanico.id)
      : orden.mecanico_id
        ? [orden.mecanico_id]
        : [],
  )
  const [mecanicos, setMecanicos] = useState<Mecanico[]>([])
  const [cargando, setCargando] = useState(true)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let vigente = true
    listarMecanicos()
      .then((datos) => { if (vigente) setMecanicos(datos) })
      .catch((fallo) => { if (vigente) setError(mensajeDeError(fallo, 'No se pudieron cargar los mecánicos.')) })
      .finally(() => { if (vigente) setCargando(false) })
    return () => { vigente = false }
  }, [])

  function alternar(mecanicoId: number) {
    setSeleccionados((actual) =>
      actual.includes(mecanicoId)
        ? actual.filter((id) => id !== mecanicoId)
        : [...actual, mecanicoId],
    )
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setGuardando(true)
    setError(null)
    try {
      const actualizada = await actualizarOrden(orden.id, {
        falla_reportada: falla.trim() || null,
        mecanico_ids: seleccionados,
      })
      onGuardada(actualizada)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo actualizar la orden.'))
      setGuardando(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-[2px]">
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-editar-orden"
        onSubmit={guardar}
        className="flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden rounded-panel border border-line bg-panel shadow-2xl"
      >
        <header className="flex items-center justify-between border-b border-line px-5 py-4">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-faint">Editar orden</p>
            <h2 id="titulo-editar-orden" className="mt-1 text-lg font-semibold">ORD-{String(orden.id).padStart(4, '0')}</h2>
          </div>
          <button type="button" onClick={onCerrar} disabled={guardando} aria-label="Cerrar" className="text-faint hover:text-foreground"><X className="h-5 w-5" /></button>
        </header>

        <div className="flex-1 space-y-5 overflow-y-auto px-5 py-5">
          <CampoAreaTexto
            id="editar-falla-orden"
            etiqueta="Falla reportada por el cliente"
            value={falla}
            onChange={(evento) => setFalla(evento.target.value)}
            rows={4}
            maxLength={2000}
            disabled={guardando}
          />

          <section>
            <div className="mb-3 flex items-center gap-2">
              <Users className="h-4 w-4 text-sky-400" />
              <h3 className="text-[12px] font-semibold">Equipo de mecánicos</h3>
            </div>
            <p className="mb-3 text-[11px] leading-5 text-faint">
              El primer seleccionado será el responsable principal. Las asignaciones anteriores se conservan inactivas en el historial.
              {seleccionados.length === 0 && ' Si no eliges ninguno, la orden quedará sin asignar.'}
            </p>
            {cargando ? (
              <LoaderCircle className="h-5 w-5 animate-spin text-muted" />
            ) : (
              <div className="grid gap-2 sm:grid-cols-2">
                {mecanicos.map((mecanico) => {
                  const seleccionado = seleccionados.includes(mecanico.id)
                  const principal = seleccionados[0] === mecanico.id
                  return (
                    <label key={mecanico.id} className={`flex items-start gap-2 rounded-panel border p-3 text-[12px] ${seleccionado ? 'border-sky-400/40 bg-sky-400/10' : 'border-line bg-white/[0.02]'}`}>
                      <input
                        type="checkbox"
                        checked={seleccionado}
                        onChange={() => alternar(mecanico.id)}
                        disabled={guardando}
                        className="mt-0.5 h-4 w-4"
                      />
                      <span>
                        <span className="block font-medium">{mecanico.nombre}</span>
                        <span className="text-[10px] text-faint">{mecanico.especialidad ?? 'General'}{principal ? ' · Responsable' : ''}</span>
                      </span>
                    </label>
                  )
                })}
              </div>
            )}
          </section>

          {error && <p role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">{error}</p>}
        </div>

        <footer className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <Boton variante="secundario" onClick={onCerrar} disabled={guardando}>Cancelar</Boton>
          <Boton type="submit" disabled={guardando || cargando}>
            {guardando && <LoaderCircle className="h-4 w-4 animate-spin" />}
            {guardando ? 'Guardando…' : 'Guardar cambios'}
          </Boton>
        </footer>
      </form>
    </div>
  )
}
