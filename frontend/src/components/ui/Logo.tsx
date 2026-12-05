interface LogoProps {
  /** Tamaño del símbolo en px. */
  tamano?: number
  /** Muestra el wordmark junto al símbolo. */
  mostrarTexto?: boolean
  className?: string
}

/**
 * Logo de Apex Elite Motorsport — Opción B "Ápice con velocidad".
 *
 * Un pico agudo (ápice) con tres líneas de velocidad a la izquierda que
 * sugieren aceleración. Monocromo con `currentColor` para adaptarse al
 * tema claro/oscuro sin duplicar assets.
 */
export function Logo({ tamano = 32, mostrarTexto = true, className = '' }: LogoProps) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg
        width={tamano}
        height={tamano}
        viewBox="0 0 64 64"
        fill="none"
        role="img"
        aria-label="Logo de Apex Elite Motorsport"
        className="shrink-0 text-foreground"
      >
        {/* Ápice: pico agudo tipo "A" sin travesaño */}
        <path d="M40 8 L58 54 H48.5 L40 31 L31.5 54 H22 Z" fill="currentColor" />
        {/* Líneas de velocidad */}
        <line x1="4" y1="26" x2="19" y2="26" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
        <line x1="4" y1="36" x2="15" y2="36" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
        <line x1="4" y1="46" x2="11" y2="46" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
      </svg>
      {mostrarTexto ? (
        <span className="flex flex-col leading-none">
          <span className="text-[13px] font-bold tracking-[0.18em] text-foreground">
            APEX ELITE
          </span>
          <span className="mt-1 text-[9px] font-semibold tracking-[0.34em] text-faint">
            MOTORSPORT
          </span>
        </span>
      ) : null}
    </span>
  )
}
