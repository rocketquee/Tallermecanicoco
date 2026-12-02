import { useCallback, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { RefreshCw } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { useAuth } from '../../context/useAuth'
import { mensajeDeError } from '../../services/errores'
import { listarMecanicos } from '../../services/mecanicos'
import { listarServiciosAdmin } from '../../services/servicios'
import { listarParametros } from '../../services/parametros'
import { listarPolizas } from '../../services/polizas'
import type { Mecanico } from '../../types/mecanicos'
import type { ServicioAdmin } from '../../types/servicios'
import type { Parametro } from '../../types/parametros'
import type { Poliza } from '../../types/polizas'
import { MecanicosAdmin } from './MecanicosAdmin'
import { ServiciosAdmin } from './ServiciosAdmin'
import { ParametrosAdmin } from './ParametrosAdmin'
import { PolizasAdmin } from './PolizasAdmin'

type Tab = 'mecanicos' | 'servicios' | 'parametros' | 'polizas'

export function Catalogos() {
  const { usuario } = useAuth()
  const [tab, setTab] = useState<Tab>('mecanicos')
  const [mecanicos, setMecanicos] = useState<Mecanico[]>([])
  const [servicios, setServicios] = useState<ServicioAdmin[]>([])
  const [parametros, setParametros] = useState<Parametro[]>([])
  const [polizas, setPolizas] = useState<Poliza[]>([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)

  const cargar = useCallback(async () => {
    setCargando(true)
    setError(null)
    try {
      const [m, s, p, pol] = await Promise.all([
        listarMecanicos(),
        listarServiciosAdmin(),
        listarParametros(),
        listarPolizas(),
      ])
      setMecanicos(m)
      setServicios(s)
      setParametros(p)
      setPolizas(pol)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudieron cargar los catálogos.'))
    } finally {
      setCargando(false)
    }
  }, [])

  useEffect(() => { void cargar() }, [cargar])

  if (usuario?.rol !== 'Administrador') return <Navigate to="/dashboard" replace />

  function guardado(mensaje: string) {
    setAviso(mensaje)
    void cargar()
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-5">
      <EncabezadoPagina
        etiqueta="Administración"
        titulo="Catálogos del taller"
        descripcion="Mecánicos, servicios y claves SAT, parámetros de negocio y pólizas de los vehículos."
        acciones={<Boton variante="secundario" onClick={() => void cargar()} disabled={cargando}><RefreshCw className="h-3.5 w-3.5" />Actualizar</Boton>}
      />
      {aviso && <p role="status" className="rounded-panel border border-positive/30 bg-positive/10 p-3 text-[12px] text-positive">{aviso}</p>}
      {error && <p role="alert" className="rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">{error}</p>}
      <div className="flex flex-wrap gap-1 rounded-panel border border-line bg-panel p-1 sm:w-fit">
        {(['mecanicos', 'servicios', 'parametros', 'polizas'] as Tab[]).map((valor) => (
          <button key={valor} onClick={() => setTab(valor)} className={`rounded-[6px] px-3 py-2 text-[12px] capitalize ${tab === valor ? 'bg-white/[0.07] text-foreground' : 'text-muted hover:text-foreground'}`}>
            {valor === 'polizas' ? 'Pólizas' : valor}
          </button>
        ))}
      </div>
      {tab === 'mecanicos' && <MecanicosAdmin datos={mecanicos} cargando={cargando} onGuardado={guardado} />}
      {tab === 'servicios' && <ServiciosAdmin datos={servicios} cargando={cargando} onGuardado={guardado} />}
      {tab === 'parametros' && <ParametrosAdmin datos={parametros} cargando={cargando} onGuardado={guardado} />}
      {tab === 'polizas' && <PolizasAdmin datos={polizas} cargando={cargando} onGuardado={guardado} />}
    </div>
  )
}
