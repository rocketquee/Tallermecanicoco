import { Suspense, useEffect, useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Menu } from 'lucide-react'
import { CargadorTaller } from '../ui/CargadorTaller'
import { Logo } from '../ui/Logo'
import { Sidebar } from './Sidebar'
import { useAuth } from '../../context/useAuth'
import { ErrorBoundary } from '../layout/ErrorBoundary'

const CLAVE_COLAPSADO = 'autopulse-sidebar-colapsado'

export function Layout() {
  const navegar = useNavigate()
  const ubicacion = useLocation()
  const { logout } = useAuth()
  const [colapsado, setColapsado] = useState(() => {
    if (typeof window === 'undefined') {
      return false
    }
    return window.localStorage.getItem(CLAVE_COLAPSADO) === '1'
  })
  const [movilAbierto, setMovilAbierto] = useState(false)

  const esDashboard = ubicacion.pathname === '/dashboard'

  useEffect(() => {
    setMovilAbierto(false)
  }, [ubicacion.pathname])

  useEffect(() => {
    window.localStorage.setItem(CLAVE_COLAPSADO, colapsado ? '1' : '0')
  }, [colapsado])

  useEffect(() => {
    if (!movilAbierto) {
      return
    }

    const overflowPrevio = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    return () => {
      document.body.style.overflow = overflowPrevio
    }
  }, [movilAbierto])

  function salir() {
    logout()
    navegar('/login', { replace: true })
  }

  function abrirMenu() {
    setMovilAbierto(true)
  }

  return (
    <div className="min-h-screen bg-surface text-foreground">
      <Sidebar
        colapsado={colapsado}
        movilAbierto={movilAbierto}
        onAlternar={() => setColapsado((valor) => !valor)}
        onCerrarMovil={() => setMovilAbierto(false)}
        onSalir={salir}
      />

      {movilAbierto ? (
        <button
          type="button"
          aria-label="Cerrar menú"
          onClick={() => setMovilAbierto(false)}
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-[2px] lg:hidden"
        />
      ) : null}

      <div
        className={`flex min-h-screen min-w-0 flex-col transition-[padding] duration-200 ease-out ${
          colapsado
            ? 'lg:pl-[var(--shell-offset-collapsed)]'
            : 'lg:pl-[var(--shell-offset)]'
        }`}
      >
        <div className="flex h-14 shrink-0 items-center justify-between border-b border-slate-800 bg-slate-950 px-4 lg:hidden">
          {/* Marca estilo APEX GP: logo en cian eléctrico + texto blanco legible */}
          <div className="flex min-w-0 items-center gap-2.5">
            <Logo
              tamano={26}
              mostrarTexto={false}
              className="[&_svg]:text-sky-400 drop-shadow-[0_0_8px_rgba(56,189,248,0.45)]"
            />
            <div className="flex min-w-0 flex-col leading-none">
              <span className="truncate text-[12px] font-black tracking-[0.12em] text-white">
                APEX ELITE MOTORSPORT
              </span>
              <span className="mt-1 text-[10px] font-medium tracking-wide text-slate-400">
                Taller de Alto Rendimiento
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={abrirMenu}
            aria-label="Abrir menú"
            className="flex h-10 w-10 items-center justify-center rounded-panel border border-line text-muted transition hover:text-foreground"
          >
            <Menu className="h-4 w-4" />
          </button>
        </div>

        <main
          className={
            esDashboard
              ? 'min-w-0 flex-1 bg-surface'
              : 'min-w-0 flex-1 bg-surface px-4 py-6 sm:px-6 lg:px-8'
          }
        >
          {/* Las pantallas se cargan por ruta; el menú lateral sigue visible
              mientras llega el chunk correspondiente. */}
          <Suspense
            fallback={
              <CargadorTaller
                etiqueta="Cargando módulo…"
                className="min-h-[60vh]"
              />
            }
          >
            <ErrorBoundary key={ubicacion.pathname}>
              <Outlet context={{ abrirMenu }} />
            </ErrorBoundary>
          </Suspense>
        </main>
      </div>
    </div>
  )
}
