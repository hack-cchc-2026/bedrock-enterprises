import { useState } from 'react'
import { ESTADO } from '../estados'
import type { T } from '../api'

/** La pared se llena de cerámicas. Solo las que llegan nuevas se colocan una por una. Va dentro de un SVG. */
export function Palmetas({ pct, estado, x, y, w, h, columnas, filas, junta = 0.7, noche }: Pick<T['Casilla'], 'pct' | 'estado'> &
  { x: number; y: number; w: number; h: number; columnas: number; filas: number; junta?: number; noche?: boolean }) {
  const total = columnas * filas, a = w / columnas, b = h / filas
  const puestas = Math.round((pct * total) / 100)
  const [v, ver] = useState({ puestas, desde: puestas })
  if (v.puestas !== puestas) ver({ puestas, desde: v.puestas })
  // Lo instalado sigue ahí aunque no se pueda entrar: la cinta va encima
  const E = ESTADO[estado === 'bloqueado' ? 'ejecucion' : estado], color = noche ? E.noche : E.color
  const ancho = a - 2 * junta, alto = b - 2 * junta
  return Array.from({ length: total }, (_, k) => {
    const puesta = k < puestas, nueva = puesta && k >= v.desde
    const px = x + (k % columnas) * a + junta, py = y + (filas - 1 - Math.floor(k / columnas)) * b + junta
    return (
      <g key={k} className={nueva ? 'nueva' : undefined} style={nueva ? { animationDelay: `${((k - v.desde) * 1500) / total}ms` } : undefined}>
        <rect x={px} y={py} width={ancho} height={alto} rx={junta} fill={puesta ? color : 'none'} stroke={puesta ? 'none' : noche ? 'var(--color-noche-3)' : 'var(--color-linea)'} strokeWidth={junta} />
        {/* El dibujo del azulejo: dos cuartos de círculo que se unen con los del lado */}
        {puesta && <path d={`M${px} ${py + alto / 2}A${ancho / 2} ${alto / 2} 0 0 0 ${px + ancho / 2} ${py}H${px}zM${px + ancho} ${py + alto / 2}A${ancho / 2} ${alto / 2} 0 0 0 ${px + ancho / 2} ${py + alto}H${px + ancho}z`} fill="#fff" opacity=".34" />}
      </g>
    )
  })
}
