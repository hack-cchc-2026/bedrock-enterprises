const TRAZOS = {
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
  atras: <path d="M15 5l-7 7 7 7" />,
}
export type NombreIcono = keyof typeof TRAZOS

export function Icono({ n, className = 'size-[1.15em]' }: { n: NombreIcono; className?: string }) {
  return (
    <svg className={`inline-block flex-none align-[-.2em] ${className}`} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{TRAZOS[n]}</svg>
  )
}
