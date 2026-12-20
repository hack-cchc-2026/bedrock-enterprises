import type { KeyboardEvent } from 'react'
import { palabra } from '../estados'
import type { T } from '../api'
import { Palmetas } from './Palmetas'

/* Planta tipo real de ARQ-01 (30 x 9 m más pasillo). Cada recinto: nombre, x, y, ancho, alto en metros. */
type Recinto = [string, number, number, number, number]
const HUMEDOS: Recinto[] = [['Baño 1', 0, 6, 1.696, 3], ['Baño 2', 1.696, 6, 1.601, 3], ['Cocina', 3.297, 6, 2.449, 3], ['Acceso', 5.746, 6, 0.754, 3]]
const TIPOS: Record<'A' | 'B', Recinto[]> = {
  A: [...HUMEDOS, ['Estar comedor', 0, 0, 2.34, 6], ['Dorm. principal', 2.34, 0, 1.625, 6], ['Dorm. 2', 3.965, 0, 1.3, 6], ['Dorm. 3', 5.265, 0, 1.235, 6]],
  B: [...HUMEDOS, ['Estar comedor', 0, 0, 2.73, 6], ['Dorm. principal', 2.73, 0, 2.08, 6], ['Dorm. 2', 4.81, 0, 1.69, 6]],
}
const DEPTOS = [['01', 0, 'A'], ['02', 6.5, 'B'], ['03', 17, 'B'], ['04', 23.5, 'A']] as const
/* El eje Y del plano va hacia arriba, por eso se invierte. */
const arriba = (y: number, h: number) => 10.5 - y - h
export function Planta({ deptos, piso, elegido, alElegir }: { deptos: T['Casilla'][]; piso: string; elegido: string; alElegir: (lote: string) => void }) {
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Plano, se puede mover hacia los lados">
      <svg className="block w-full min-w-[620px]" viewBox="-.2 -.1 30.4 12.9" role="group" aria-label={`Planta del piso ${piso} con el avance de los baños`}>
        <rect width="30" height="1.5" fill="none" stroke="var(--color-noche-3)" strokeWidth=".06" />
        <text x="15" y="1" fontSize=".66" textAnchor="middle" fill="var(--color-noche-4)">Pasillo exterior</text>
        {DEPTOS.map(([u, x0, tipo]) => {
          const d = deptos.find((x) => x.lote === piso + u)
          if (!d) return null
          const es = d.lote === elegido
          const elegir = () => alElegir(d.lote)
          return (
            <g key={u} role="button" tabIndex={0} aria-pressed={es} aria-label={`Departamento ${d.lote}, ${palabra(d)}`} className="cursor-pointer"
              onClick={elegir} onKeyDown={(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); elegir() } }}>
              {TIPOS[tipo].map(([n, x1, y, w, h]) => {
                const x = x0 + x1, yy = arriba(y, h), cx = x + w / 2, cy = yy + h / 2 + 0.15
                return (
                  <g key={n}>
                    <rect x={x} y={yy} width={w} height={h} fill="var(--color-noche-2)" stroke="var(--color-noche-3)" strokeWidth=".06" />
                    {n.startsWith('Baño') ? <Palmetas pct={d.pct} estado={d.estado} x={x} y={yy} w={w} h={h} columnas={5} filas={9} junta={0.035} noche />
                      : n !== 'Acceso' && <text x={cx} y={cy} fontSize=".66" textAnchor="middle" fill="var(--color-noche-4)" transform={h > 5 ? `rotate(-90 ${cx} ${cy - 0.1})` : undefined}>{n}</text>}
                  </g>
                )
              })}
              <rect x={x0} y="1.5" width="6.5" height="9" fill="none" stroke={es ? '#fff' : 'var(--color-noche-4)'} strokeWidth={es ? 0.26 : 0.1} />
              <rect x={x0} y="10.7" width="6.5" height="2" fill={es ? '#fff' : 'var(--color-noche-2)'} />
              <g textAnchor="middle" fill={es ? 'var(--color-tinta)' : '#fff'}>
                <text x={x0 + 3.25} y="11.6" fontSize="1" fontWeight="600">{d.lote}</text>
                <text x={x0 + 3.25} y="12.4" fontSize=".72" fontWeight="600">{palabra(d)}</text>
              </g>
            </g>
          )
        })}
        <rect x="13" y="1.5" width="4" height="9" fill="none" stroke="var(--color-noche-4)" strokeWidth=".1" />
        {Array.from({ length: 14 }, (_, i) => <path key={i} d={`M13.3 ${10 - i * 0.28}h3.4`} stroke="var(--color-noche-3)" strokeWidth=".05" />)}
        <text x="15" y="5" fontSize=".66" textAnchor="middle" fill="var(--color-noche-4)">Escalera</text>
      </svg>
    </div>
  )
}
