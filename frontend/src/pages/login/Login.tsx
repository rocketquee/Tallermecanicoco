import { Navigate } from 'react-router-dom'
import { LoginForm } from '../../components/login/LoginForm'
import { Logo } from '../../components/ui/Logo'
import { useAuth } from '../../context/useAuth'

/**
 * Pantalla de inicio de sesión con estética "APEX GP" (estilo F1):
 * fondo oscuro profundo (slate-950), haz de luz cian diagonal, patrón
 * sutil de líneas de velocidad y textos de alto contraste para leerse
 * con facilidad en el taller. La lógica de autenticación no cambia.
 */
export function Login() {
  const { isAuthenticated, isLoading, sessionError } = useAuth()

  if (isLoading) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-slate-950 text-sm text-slate-300">
        Verificando sesión…
      </main>
    )
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <main className="relative min-h-svh overflow-hidden bg-slate-950 text-foreground">
      {/* Fondo estilo F1: líneas de velocidad + haz de luz cian diagonal */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        {/* Patrón sutil de líneas diagonales de velocidad */}
        <div className="absolute inset-0 bg-[repeating-linear-gradient(115deg,transparent_0px,transparent_14px,rgba(56,189,248,0.05)_14px,rgba(56,189,248,0.05)_15px)]" />
        {/* Haz de luz diagonal (sensación de velocidad) */}
        <div className="absolute -right-32 -top-40 h-[36rem] w-[36rem] rotate-12 bg-gradient-to-tr from-sky-500/10 to-transparent blur-3xl" />
        <div className="absolute -bottom-48 -left-32 h-[26rem] w-[26rem] rounded-full bg-sky-500/10 blur-[120px]" />
        {/* Degradado inferior para anclar la tarjeta */}
        <div className="absolute inset-x-0 bottom-0 h-48 bg-gradient-to-t from-black/60 to-transparent" />
      </div>

      <div className="relative flex min-h-svh items-center justify-center px-5 py-12">
        <div className="relative w-full max-w-[420px] overflow-hidden rounded-panel border border-slate-700/70 bg-slate-900/80 p-8 shadow-[0_24px_60px_-24px_rgba(0,0,0,0.85)] backdrop-blur-sm">
          {/* Línea superior cian, como línea de meta */}
          <div
            aria-hidden="true"
            className="absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-sky-400 to-transparent"
          />

          {/* Logo centrado en cian eléctrico */}
          <div className="mb-7 flex justify-center">
            <Logo
              tamano={56}
              mostrarTexto={false}
              className="[&_svg]:text-sky-400 drop-shadow-[0_0_14px_rgba(56,189,248,0.5)]"
            />
          </div>

          <header className="mb-7 text-center">
            <h1 className="text-[28px] leading-tight font-black tracking-tight text-white">
              Iniciar sesión
            </h1>
            <p className="mt-2 text-sm font-medium text-slate-300">
              Servicio Automotriz de Alto Desempeño
            </p>
          </header>

          {sessionError ? (
            <p
              role="alert"
              className="mb-4 rounded-panel border border-negative/25 bg-negative/10 px-3.5 py-3 text-[13px] text-negative"
            >
              {sessionError}
            </p>
          ) : null}

          <LoginForm />

          <p className="mt-6 text-center text-[11px] leading-4 text-slate-400">
            Acceso restringido a personal autorizado. Toda la actividad queda
            registrada.
          </p>
        </div>
      </div>
    </main>
  )
}
