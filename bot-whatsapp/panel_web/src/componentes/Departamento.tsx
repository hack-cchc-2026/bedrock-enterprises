import type { KeyboardEvent } from 'react'
import { ESTADO, palabra } from '../estados'
import type { T } from '../api'
import { Trazo } from './Icono'
import { Palmetas } from './Palmetas'

export const ALTO = 68

/** Un departamento en la fachada: número, estado y sus palmetas. */
export function Departamento({ d, x, y, w, elegido, alElegir }: { d: T['Casilla']; x: number; y: number; w: number; elegido: boolean; alElegir?: (lote: string) => void }) {
  const E = ESTADO[d.estado]
  const elegir = () => alElegir?.(d.lote)
  const boton = alElegir && {
    role: 'button', tabIndex: 0, 'aria-pressed': elegido, onClick: elegir, className: 'group cursor-pointer focus:outline-none',
    onKeyDown: (e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); elegir() } },
  }
  const columnas = Math.floor((w - 13) / 8.5)
  return (
    <g aria-label={`Departamento ${d.lote}, ${palabra(d)}`} {...boton}>
      <rect x={x + 1} y={y} width={w - 2} height={ALTO} fill={elegido ? '#23525a' : 'var(--color-hondo)'} className="group-hover:fill-[#1d484c]" />
      <text x={x + 7} y={y + 20} fontSize="21" fontWeight="600" fill="#fff">{d.lote}</text>
      <svg x={x + w - 23} y={y + 5} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke={E.noche} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><Trazo n={E.icono} /></svg>
      <text x={x + 7} y={y + 34} fontSize="12.4" fill={E.noche === '#4d7073' ? 'var(--color-niebla)' : E.noche} className="max-sm:hidden">{d.estado === 'ejecucion' ? `Va en ${d.pct}%` : E.corta}</text>
      <Palmetas pct={d.pct} estado={d.estado} x={x + 6.5} y={y + 39} w={w - 13} h={25} columnas={columnas} filas={3} />
      <rect x={x + 1} y={y} width={w - 2} height={ALTO} fill="none" stroke="#fff" strokeWidth="2" className={elegido ? '' : 'opacity-0 group-focus-visible:opacity-100'} />
    </g>
  )
}
