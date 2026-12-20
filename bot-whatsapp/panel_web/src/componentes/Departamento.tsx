import type { KeyboardEvent } from 'react'
import { ESTADO, palabra } from '../estados'
import type { T } from '../api'
import { Trazo } from './Icono'
import { Palmetas } from './Palmetas'

export const ALTO = 88

/** Azul mientras lo revisa; después, según lo que pasó. */
const MARCA = {
  leyendo: ['var(--color-cobalto-c)', 'var(--color-cobalto)'],
  buena: ['var(--color-listo-c)', 'var(--color-listo)'],
  mala: ['var(--color-bloqueado-c)', 'var(--color-bloqueado)'],
  duda: ['var(--color-respaldo-c)', 'var(--color-respaldo)'],
  freno: ['var(--color-respaldo-c)', 'var(--color-respaldo)'],
} as const
export type Marca = keyof typeof MARCA

interface Props { d: T['Casilla']; x: number; y: number; w: number; elegido: boolean; marca?: Marca; alElegir?: (lote: string) => void }

/** Un departamento en la fachada: número, estado y la pared que se va llenando. */
export function Departamento({ d, x, y, w, elegido, marca, alElegir }: Props) {
  const E = ESTADO[d.estado]
  const elegir = () => alElegir?.(d.lote)
  const boton = alElegir && {
    role: 'button', tabIndex: 0, 'aria-pressed': elegido, onClick: elegir,
    onKeyDown: (e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); elegir() } },
  }
  const ancho = w - 18
  const [fondo, borde] = marca ? MARCA[marca] : ['#fff', 'var(--color-cobalto)']
  return (
    <g aria-label={`Departamento ${d.lote}, ${palabra(d)}`} {...boton} className={alElegir && 'group cursor-pointer focus:outline-none'}>
      <rect x={x + 1.5} y={y} width={w - 3} height={ALTO} fill={fondo} className={`transition-[fill] duration-500 ${marca ? '' : 'group-hover:fill-cobalto-c'}`} />
      <text x={x + 9} y={y + 23} fontSize="20" fontWeight="600" letterSpacing="-.4" fill="var(--color-tinta)">{d.lote}</text>
      <text x={x + w - 28} y={y + 21} fontSize="11.5" fontWeight="500" textAnchor="end" fill="var(--color-tinta-2)">{d.estado === 'ejecucion' ? `${d.pct}%` : E.corta}</text>
      <svg x={x + w - 24} y={y + 9.5} width="15" height="15" viewBox="0 0 24 24" fill="none" stroke={d.estado === 'pendiente' ? 'var(--color-reconocido)' : E.color} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><Trazo n={E.icono} /></svg>
      <Palmetas pct={d.pct} estado={d.estado} x={x + 9} y={y + 32} w={ancho} h={48} columnas={Math.round(ancho / 12)} filas={4} />
      {d.estado === 'bloqueado' && (
        <g className="cinta">
          <g transform={`rotate(-9 ${x + w / 2} ${y + 56})`}><rect x={x + 7} y={y + 49} width={w - 14} height="14" fill="url(#franjas)" /></g>
        </g>
      )}
      <rect x={x + 3} y={y + 1.5} width={w - 6} height={ALTO - 3} fill="none" stroke={borde} strokeWidth="3" className={`transition-[opacity,stroke] duration-500 ${elegido || marca ? '' : 'opacity-0 group-focus-visible:opacity-100'}`} />
    </g>
  )
}
