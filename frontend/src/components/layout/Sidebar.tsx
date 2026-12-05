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
      className={`fixed inset-y-0 left-0 z-40 flex w-[272px] flex-col border-r border-zinc-900 bg-[#111111] transition-[width,transform] duration-200 ease-out lg:translate-x-0 ${
        movilAbierto ? 'translate-x-0' : '-translate-x-full'
      } ${
        colapsado
          ? 'lg:w-[var(--sidebar-collapsed)]'
          : 'lg:w-[var(--sidebar-width)]'
      }`}
    >
      {/* Marca y control para colapsar: logo blanco sobre fondo gris muy
          oscuro con borde inferior gris. */}
      <div
        className={`flex h-14 shrink-0 items-center gap-2.5 border-b border-zinc-900 px-3 ${
          colapsado ? 'lg:justify-center lg:px-0' : ''
        }`}
      >
        <Logo
          tamano={26}
          mostrarTexto={false}
          className="shrink-0 [&_svg]:text-white"
        />
        <span
          className={`min-w-0 flex-1 truncate text-[12px] font-black tracking-[0.12em] text-white ${
            colapsado ? 'lg:hidden' : ''
          }`}
        >
          APEX ELITE MOTORSPORT
        </span>

        <button
          type="button"
          onClick={onAlternar}
          aria-label={colapsado ? 'Expandir menú' : 'Colapsar menú'}
          title={colapsado ? 'Expandir menú' : 'Colapsar menú'}
          className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-panel text-zinc-500 transition hover:bg-zinc-800 hover:text-white lg:flex"
        >
          <PanelLeft className="h-4 w-4" />
        </button>

        <button
          type="button"
          onClick={onCerrarMovil}
          aria-label="Cerrar menú"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-panel text-zinc-500 transition hover:bg-zinc-800 hover:text-white lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <p
        className={`px-3 pt-4 pb-1 text-[10px] font-semibold tracking-[0.18em] text-zinc-500 uppercase ${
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
                `group flex min-h-11 items-center gap-2.5 rounded-panel px-3 py-2 text-sm font-medium no-underline transition-colors duration-150 xl:min-h-9 ${
                  colapsado ? 'lg:justify-center lg:px-0' : ''
                } ${
                  isActive
                    ? 'bg-zinc-800 text-white'
                    : 'text-zinc-400 hover:bg-zinc-800/50 hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icono
                    className={`h-4 w-4 shrink-0 transition-colors ${
                      isActive
                        ? 'text-white'
                        : 'text-zinc-500 group-hover:text-zinc-300'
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

      <div className="mt-auto shrink-0 border-t border-zinc-900 p-2">
        <div
          className={`flex items-center gap-2.5 rounded-panel px-1.5 py-2 ${
            colapsado ? 'lg:justify-center' : ''
          }`}
        >
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-zinc-800 bg-zinc-800 text-[10px] font-bold text-zinc-200">
            {iniciales || 'AP'}
          </span>
          <div className={`min-w-0 flex-1 ${colapsado ? 'lg:hidden' : ''}`}>
            <p className="truncate text-sm font-semibold text-white">
              {nombre}
            </p>
            <p className="truncate text-xs text-zinc-500">
              {etiquetaRol(usuario?.rol)}
            </p>
          </div>
          <button
            type="button"
            onClick={onSalir}
            aria-label="Cerrar sesión"
            title="Cerrar sesión"
            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-panel text-zinc-500 transition hover:bg-zinc-800 hover:text-white ${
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
