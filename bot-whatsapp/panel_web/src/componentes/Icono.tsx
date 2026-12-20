const TRAZOS = {
  campana: <path d="M5 17h14l-2-4V9a5 5 0 0 0-10 0v4zM10 20q2 2 4 0M12 2v2" />,
  vacio: <rect x="4" y="4" width="16" height="16" strokeDasharray="4 3" />,
  llana: <path d="M4 16h16v3H4zM12 16V9h5" />,
  camara: <><path d="M3 8h4l2-3h6l2 3h4v11H3z" /><circle cx="12" cy="13" r="3.5" /></>,
  check: <path d="M4 13l5 5L20 6" />,
  timbre: <path d="M5 20h14M7 16h10v-3h-3c0-3 2-4 2-6a4 4 0 0 0-8 0c0 2 2 3 2 6H7z" />,
  alto: <><circle cx="12" cy="12" r="9" /><path d="M6 18L18 6" /></>,
  casa: <path d="M3 11l9-8 9 8M6 9v11h12V9" />,
  obra: <path d="M4 21V5h10v16M14 10h6v11M7 9h4M7 13h4M7 17h4M2 21h20" />,
  plata: <><rect x="3" y="6" width="18" height="12" /><circle cx="12" cy="12" r="3" /></>,
  boleta: <path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6" />,
  reloj: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l4 2" /></>,
  caja: <path d="M3 8l9-5 9 5v9l-9 5-9-5zM3 8l9 5 9-5M12 13v9" />,
  cerrar: <path d="M6 6l12 12M18 6L6 18" />,
  atras: <path d="M15 5l-7 7 7 7" />,
  pregunta: <path d="M4 5h16v12h-9l-4 4v-4H4zM9.8 9.2a2.3 2.3 0 1 1 3.2 2.1c-.7.3-1 .7-1 1.2M12 14.6v.1" />,
  idea: <path d="M9 18h6M10 21h4M8.5 14.5a6 6 0 1 1 7 0c-.6.5-.9 1-1 1.5h-5c-.1-.5-.4-1-1-1.5z" />,
  audio: <path d="M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM6 11a6 6 0 0 0 12 0M12 17v4" />,
}
export type NombreIcono = keyof typeof TRAZOS

/** Solo el trazo, para dibujarlo dentro de otro SVG. */
export function Trazo({ n }: { n: NombreIcono }) {
  return TRAZOS[n]
}

export function Icono({ n, className = 'size-[1.15em]' }: { n: NombreIcono; className?: string }) {
  return (
    <svg className={`inline-block flex-none align-[-.2em] ${className}`} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{TRAZOS[n]}</svg>
  )
}

/** Dos eslabones cruzados. `claro` es para fondos oscuros. */
export function Marca({ claro }: { claro?: boolean }) {
  const tinta = claro ? '#fff' : 'var(--color-tinta)'
  return (
    <span className="flex items-center gap-2.5 text-[22px] leading-none font-semibold tracking-[-.04em]" style={{ color: tinta }}>
      <svg viewBox="0 0 34 22" className="h-[20px] w-[31px]" fill="none" strokeWidth="4.4" aria-hidden="true">
        <rect x="2.2" y="2.2" width="17.6" height="17.6" rx="5" stroke={tinta} />
        <rect x="14.2" y="2.2" width="17.6" height="17.6" rx="5" stroke="var(--color-cobalto)" />
        <path d="M19.8 11v3.8a5 5 0 0 1-5 5H13" stroke={tinta} />
      </svg>
      Katena
    </span>
  )
}
