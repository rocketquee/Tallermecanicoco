import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { CircleAlert } from 'lucide-react'
import { clasesBoton } from '../ui/estilosBoton'

interface Props {
  children: ReactNode
}

interface State {
  error: Error | null
}

/**
 * Evita que un error al dibujar una pantalla deje toda la aplicación en gris.
 * En el Layout se usa con key={ruta}: al navegar a otra ruta se reinicia solo.
 */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Error al mostrar la pantalla:', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <div
          role="alert"
          className="mx-auto mt-10 max-w-md rounded-panel border border-negative/30 bg-negative/10 p-6 text-center"
        >
          <CircleAlert className="mx-auto h-8 w-8 text-negative" strokeWidth={1.8} />
          <h3 className="mt-3 text-[14px] font-semibold text-foreground">
            Esta pantalla tuvo un problema
          </h3>
          <p className="mt-1 text-[12px] leading-5 text-muted">
            Puedes usar el menú para ir a otra sección. Si se repite, avisa al administrador.
          </p>
          <p className="mt-3 font-mono text-[10px] break-words text-faint">
            {this.state.error.message}
          </p>
          <a href="/dashboard" className={`${clasesBoton('primario')} mt-4`}>
            Volver al inicio
          </a>
        </div>
      )
    }
    return this.props.children
  }
}