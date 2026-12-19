import { useState } from 'react'
import { ESTADO } from '../estados'
import type { T } from '../api'

/** El recinto se llena de cerámicas. Solo las que llegan nuevas se colocan una por una. Va dentro de un SVG. */
export function Palmetas({ pct, estado, x, y, w, h, columnas, filas, junta = 0.5 }: Pick<T['Casilla'], 'pct' | 'estado'> &
  { x: number; y: number; w: number; h: number; columnas: number; filas: number; junta?: number }) {
  const total = columnas * filas, a = w / columnas, b = h / filas
  const puestas = Math.round((pct * total) / 100)
  const [v, ver] = useState({ puestas, desde: puestas })
  if (v.puestas !== puestas) ver({ puestas, desde: v.puestas })
  const color = ESTADO[estado].noche
  const vacia = estado === 'bloqueado' ? color : '#3d6063'
  return Array.from({ length: total }, (_, k) => {
    const puesta = k < puestas, nueva = puesta && k >= v.desde
    return (
      <rect key={k} x={x + (k % columnas) * a + junta} y={y + (filas - 1 - Math.floor(k / columnas)) * b + junta}
        width={a - 2 * junta} height={b - 2 * junta} fill={puesta ? color : 'none'}
        stroke={puesta ? 'none' : vacia} strokeWidth={junta}
        className={nueva ? 'nueva' : undefined} style={nueva ? { animationDelay: `${((k - v.desde) * 1600) / total}ms` } : undefined} />
    )
  })
}
