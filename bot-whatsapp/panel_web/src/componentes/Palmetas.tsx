import { useState } from 'react'
import { ESTADO } from '../estados'
import type { T } from '../api'

const C = 10, F = 3, TOTAL = C * F

/** El departamento se llena de cerámicas. Solo las que llegan nuevas se colocan una por una. */
export function Palmetas({ pct, estado }: Pick<T['Casilla'], 'pct' | 'estado'>) {
  const puestas = Math.round((pct * TOTAL) / 100)
  const [v, ver] = useState({ puestas, desde: puestas })
  if (v.puestas !== puestas) ver({ puestas, desde: v.puestas })
  return (
    <svg className="mt-auto block w-full" viewBox={`0 0 ${C * 10} ${F * 10}`} aria-hidden="true">
      {Array.from({ length: TOTAL }, (_, k) => {
        const puesta = k < puestas, nueva = puesta && k >= v.desde
        return (
          <rect key={k} x={(k % C) * 10 + 0.6} y={(F - 1 - Math.floor(k / C)) * 10 + 0.6} width="8.8" height="8.8"
            fill={puesta ? ESTADO[estado].relleno : '#fff'} strokeWidth=".9"
            stroke={puesta ? 'none' : estado === 'bloqueado' ? 'var(--color-bloqueado)' : 'var(--color-losa)'}
            className={nueva ? 'nueva' : undefined} style={nueva ? { animationDelay: `${(k - v.desde) * 55}ms` } : undefined} />
        )
      })}
    </svg>
  )
}
