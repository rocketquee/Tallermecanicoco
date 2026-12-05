import { NavLink } from 'react-router-dom'
import { LogOut, PanelLeft, X } from 'lucide-react'
import { navegacionParaRol } from '../../lib/navegacion-dashboard'
import { etiquetaRol } from '../../lib/roles'
import { useAuth } from '../../context/useAuth'
import { Logo } from '../ui/Logo'

interface Props {
  colapsado: boolean
  movilAbierto: boolean
  onAlternar: () => void
  onCerrarMovil: () => void
  onSalir: () => void
}

export function Sidebar({
  colapsado,
  movilAbierto,
  onAlternar,
  onCerrarMovil,
  onSalir,
}: Props) {
  const { usuario } = useAuth()
  const navegacion = navegacionParaRol(usuario?.rol)
  const nombre = usuario?.nombre ?? 'Usuario'
  const iniciales = nombre
    .split(' ')
    .map((parte) => parte[0])
    .filter(Boolean)
    .slice(0, 2)
    .join('')
    .toUpperCase()

  return (
    <aside
      className={`fixed inset-y-0 left-0 z-40 flex w-[272px] flex-col border-r border-slate-800 bg-slate-950 transition-[width,transform] duration-200 ease-out lg:translate-x-0 ${
        movilAbierto ? 'translate-x-0' : '-translate-x-full'
      } ${
        colapsado
          ? 'lg:w-[var(--sidebar-collapsed)]'
          : 'lg:w-[var(--sidebar-width)]'
      }`}
    >
      {/* Marca APEX GP y control para colapsar: logo en cian eléctrico sobre
          fondo oscuro profundo con borde inferior sutil. */}
      <div
        className={`flex h-14 shrink-0 items-center gap-2.5 border-b border-slate-800 px-3 ${
          colapsado ? 'lg:justify-center lg:px-0' : ''
        }`}
      >
        <Logo
          tamano={26}
          mostrarTexto={false}
          className="shrink-0 [&_svg]:text-sky-400 drop-shadow-[0_0_8px_rgba(56,189,248,0.45)]"
        />
        <div
          className={`flex min-w-0 flex-1 flex-col leading-none ${
            colapsado ? 'lg:hidden' : ''
          }`}
        >
          <span className="truncate text-[12px] font-black tracking-[0.12em] text-white">
            APEX ELITE MOTORSPORT
          </span>
          <span className="mt-1 text-xs font-medium tracking-wide text-slate-400">
            Taller de Alto Rendimiento
          </span>
        </div>

        <button
          type="button"
          onClick={onAlternar}
          aria-label={colapsado ? 'Expandir menú' : 'Colapsar menú'}
          title={colapsado ? 'Expandir menú' : 'Colapsar menú'}
          className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-panel text-slate-400 transition hover:bg-slate-800 hover:text-white lg:flex"
        >
          <PanelLeft className="h-4 w-4" />
        </button>

        <button
          type="button"
          onClick={onCerrarMovil}
          aria-label="Cerrar menú"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-panel text-slate-400 transition hover:bg-slate-800 hover:text-white lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <p
        className={`px-3 pt-4 pb-1 text-[10px] font-semibold tracking-[0.18em] text-slate-500 uppercase ${
          colapsado ? 'lg:hidden' : ''
        }`}
      >
        Plataforma
      </p>

      <nav
        aria-label="Navegación principal"
        className="flex-1 overflow-y-auto px-2 pb-3"
      >
        <div className="space-y-0.5">
          {navegacion.map(({ etiqueta, ruta, icono: Icono }) => (
            <NavLink
              key={ruta}
              to={ruta}
              end={ruta === '/dashboard'}
              onClick={onCerrarMovil}
              title={etiqueta}
              className={({ isActive }) =>
                `group flex min-h-11 items-center gap-2.5 rounded-l-none rounded-r-panel border-l-2 px-3 py-2 text-sm font-medium no-underline transition-colors duration-150 xl:min-h-9 ${
                  colapsado ? 'lg:justify-center lg:px-0' : ''
                } ${
                  isActive
                    ? 'border-sky-500 bg-slate-800 text-white'
                    : 'border-transparent text-slate-300 hover:border-sky-500 hover:bg-slate-800/50 hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icono
                    className={`h-4 w-4 shrink-0 transition-colors ${
                      isActive
                        ? 'text-sky-400'
                        : 'text-slate-500 group-hover:text-sky-400'
                    }`}
                  />
                  <span
                    className={`min-w-0 truncate ${
                      colapsado ? 'lg:hidden' : ''
                    }`}
                  >
                    {etiqueta}
                  </span>
                </>
              )}
            </NavLink>
          ))}
        </div>
      </nav>

      <div className="mt-auto shrink-0 border-t border-slate-800 p-2">
        <div
          className={`flex items-center gap-2.5 rounded-panel px-1.5 py-2 ${
            colapsado ? 'lg:justify-center' : ''
          }`}
        >
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-slate-700 bg-slate-800 text-[10px] font-bold text-sky-300">
            {iniciales || 'AP'}
          </span>
          <div className={`min-w-0 flex-1 ${colapsado ? 'lg:hidden' : ''}`}>
            <p className="truncate text-sm font-semibold text-white">
              {nombre}
            </p>
            <p className="truncate text-xs text-slate-400">
              {etiquetaRol(usuario?.rol)}
            </p>
          </div>
          <button
            type="button"
            onClick={onSalir}
            aria-label="Cerrar sesión"
            title="Cerrar sesión"
            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-panel text-slate-400 transition hover:bg-slate-800 hover:text-white ${
              colapsado ? 'lg:hidden' : ''
            }`}
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </aside>
  )
}
