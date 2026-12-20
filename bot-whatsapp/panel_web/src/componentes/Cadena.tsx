import type { ReactNode } from 'react'

export interface Eslabon { clave: string; color: string; contenido: ReactNode; ahora?: boolean }

/** Etapas o plata que pasa de un eslabón al siguiente. En el celular la cadena cuelga hacia abajo. */
export function Cadena({ eslabones, className = '' }: { eslabones: Eslabon[]; className?: string }) {
  return (
    <ol className={`cadena ${className}`} style={{ '--n': eslabones.length }}>
      {eslabones.map((e, i) => (
        <li key={e.clave} aria-current={e.ahora ? 'step' : undefined} style={{ '--c': e.color }}>
          <i aria-hidden="true" />{i < eslabones.length - 1 && <i aria-hidden="true" />}
          {e.contenido}
        </li>
      ))}
    </ol>
  )
}
