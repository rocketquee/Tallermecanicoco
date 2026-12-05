import { Navigate } from 'react-router-dom'
import { LoginForm } from '../../components/login/LoginForm'
import { Logo } from '../../components/ui/Logo'
import { useAuth } from '../../context/useAuth'

/**
 * Pantalla de inicio de sesión con estilo "Dark Tech Dashboard":
 * fondo negro puro, tarjeta simple con borde gris, logo blanco centrado
 * y textos de alto contraste. La lógica de autenticación no cambia.
 */
export function Login() {
  const { isAuthenticated, isLoading, sessionError } = useAuth()

  if (isLoading) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-[#0a0a0a] text-sm text-zinc-400">
        Verificando sesión…
      </main>
    )
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <main className="flex min-h-svh items-center justify-center bg-[#0a0a0a] px-5 py-12 text-foreground">
      <div className="w-full max-w-[420px] rounded-panel border border-zinc-800 bg-[#111111] p-8">
        {/* Logo centrado en blanco */}
        <div className="mb-7 flex justify-center">
          <Logo
            tamano={48}
            mostrarTexto={false}
            className="[&_svg]:text-white"
          />
        </div>

        <header className="mb-7 text-center">
          <h1 className="text-[28px] leading-tight font-bold tracking-tight text-white">
            Iniciar sesión
          </h1>
          <p className="mt-2 text-sm text-zinc-400">
            Taller de Alto Rendimiento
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

        <p className="mt-6 text-center text-xs leading-4 text-zinc-500">
          Acceso restringido a personal autorizado. Toda la actividad queda
          registrada.
        </p>
      </div>
    </main>
  )
}
