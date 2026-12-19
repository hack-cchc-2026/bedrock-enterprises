import type { KeyboardEvent } from 'react'
import { ESTADO, palabra } from '../estados'
import type { T } from '../api'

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
const C = 5, F = 9

function Bano({ x, y, w, h, d }: { x: number; y: number; w: number; h: number; d: T['Casilla'] }) {
  const puestas = Math.round((d.pct * C * F) / 100), a = w / C, b = h / F
  return Array.from({ length: C * F }, (_, k) => (
    <rect key={k} x={x + (k % C) * a + 0.03} y={y + (F - 1 - Math.floor(k / C)) * b + 0.03} width={a - 0.06} height={b - 0.06}
      fill={k < puestas ? ESTADO[d.estado].relleno : '#fff'} stroke={k < puestas ? 'none' : '#B9C0C5'} strokeWidth=".03" />
  ))
}

export function Planta({ deptos, piso, elegido, alElegir }: { deptos: T['Casilla'][]; piso: string; elegido: string; alElegir: (lote: string) => void }) {
  return (
    <div className="overflow-x-auto bg-blanco p-3.5" tabIndex={0} role="region" aria-label="Plano, se puede mover hacia los lados">
      <svg className="block w-full min-w-[750px] font-texto" viewBox="-.2 -.1 30.4 12.9" role="group" aria-label={`Planta del piso ${piso} con el avance de los baños`}>
        <rect width="30" height="1.5" fill="#ECEEEF" />
        <text x="15" y="1" fontSize=".66" textAnchor="middle" fill="#4D5B66">Pasillo exterior</text>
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
                    <rect x={x} y={yy} width={w} height={h} fill="#fff" stroke="#9AA4AB" strokeWidth=".06" />
                    {n.startsWith('Baño') ? <Bano x={x} y={yy} w={w} h={h} d={d} />
                      : n !== 'Acceso' && <text x={cx} y={cy} fontSize=".66" textAnchor="middle" fill="#4D5B66" transform={h > 5 ? `rotate(-90 ${cx} ${cy - 0.1})` : undefined}>{n}</text>}
                  </g>
                )
              })}
              <rect x={x0} y="1.5" width="6.5" height="9" fill="none" stroke="#1B2730" strokeWidth={es ? 0.3 : 0.15} />
              <rect x={x0} y="10.7" width="6.5" height="2" fill={es ? '#1B2730' : '#ECEEEF'} />
              <g textAnchor="middle" fill={es ? '#fff' : '#1B2730'} className="font-titulo">
                <text x={x0 + 3.25} y="11.6" fontSize=".95" fontWeight="700">{d.lote}</text>
                <text x={x0 + 3.25} y="12.4" fontSize=".72" fontWeight="600">{palabra(d)}</text>
              </g>
            </g>
          )
        })}
        <rect x="13" y="1.5" width="4" height="9" fill="#DDE1E4" stroke="#1B2730" strokeWidth=".15" />
        {Array.from({ length: 14 }, (_, i) => <path key={i} d={`M13.3 ${10 - i * 0.28}h3.4`} stroke="#66747F" strokeWidth=".05" />)}
        <text x="15" y="5" fontSize=".66" textAnchor="middle" fill="#1B2730">Escalera</text>
      </svg>
    </div>
  )
}
