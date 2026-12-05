import { Navigate } from 'react-router-dom'
import { LoginForm } from '../../components/login/LoginForm'
import { Logo } from '../../components/ui/Logo'
import { useAuth } from '../../context/useAuth'

/**
 * Pantalla de inicio de sesión con fondo premium (degradados oscuros
 * sutiles sobre la superficie) y el logo centrado arriba del formulario.
 */
export function Login() {
  const { isAuthenticated, isLoading, sessionError } = useAuth()

  if (isLoading) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-surface text-[12px] text-muted">
        Verificando sesión…
      </main>
    )
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <main className="relative min-h-svh overflow-hidden bg-surface text-foreground">
      {/* Fondo premium: degradados oscuros sutiles */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        <div className="absolute -top-40 left-1/2 h-[30rem] w-[46rem] -translate-x-1/2 rounded-full bg-white/[0.05] blur-[120px]" />
        <div className="absolute -bottom-48 -left-32 h-[26rem] w-[26rem] rounded-full bg-sky-500/[0.08] blur-[130px]" />
        <div className="absolute -right-32 top-1/3 h-[24rem] w-[24rem] rounded-full bg-violet-500/[0.07] blur-[120px]" />
        <div className="absolute inset-x-0 bottom-0 h-44 bg-gradient-to-t from-black/50 to-transparent" />
      </div>

      <div className="relative flex min-h-svh items-center justify-center px-5 py-12">
        <div className="w-full max-w-[400px] rounded-panel border border-line bg-panel/80 p-8 shadow-[0_24px_60px_-24px_rgba(0,0,0,0.8)] backdrop-blur-sm">
          {/* Logo centrado arriba del formulario */}
          <div className="mb-8 flex justify-center">
            <Logo tamano={52} />
          </div>

          <header className="mb-6 text-center">
            <h2 className="text-[23px] leading-tight font-semibold tracking-tight text-foreground">
              Iniciar sesión
            </h2>
            <p className="mt-2 text-[13px] text-muted">
              Ingresa con tu cuenta del taller.
            </p>
          </header>

          {sessionError ? (
            <p
              role="alert"
              className="mb-4 rounded-panel border border-negative/25 bg-negative/10 px-3.5 py-3 text-[12px] text-negative"
            >
              {sessionError}
            </p>
          ) : null}

          <LoginForm />

          <p className="mt-6 text-center text-[10px] leading-4 text-faint">
            Acceso restringido a personal autorizado. Toda la actividad queda
            registrada.
          </p>
        </div>
      </div>
    </main>
  )
}
