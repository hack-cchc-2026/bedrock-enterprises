import { ESTADO, porPiso } from '../estados'
import type { T } from '../api'
import { ALTO, Departamento, type Marca } from './Departamento'
import { Icono } from './Icono'

const LOSA = 7, DX = 44, DY = 24, FIERRO = 12, X0 = 3
const ancho = (n: number) => (n <= 2 ? 196 : n === 3 ? 164 : 140)

interface Props {
  deptos: T['Casilla'][]
  elegido?: string
  alElegir?: (lote: string) => void
  /** Los departamentos de los que habla el mensaje, y con qué color se marcan. */
  marcados?: string[]
  marca?: Marca
  className?: string
}

/** El edificio de porcelana sobre el plano: fachada de frente, techo y costado en perspectiva. */
export function Edificio({ deptos, elegido, alElegir, marcados = [], marca = 'leyendo', className = 'max-h-[560px]' }: Props) {
  const por = new Map(deptos.map((d) => [d.lote, d]))
  const pisos = porPiso(deptos)
  const n = Math.max(...pisos.map(([, l]) => l.length)), w = ancho(n), frente = n * w
  const techo = FIERRO + DY, xR = X0 + frente, paso = ALTO + LOSA
  const suelo = techo + pisos.length * paso + LOSA
  const W = xR + DX + 5, H = suelo + 13

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className={`mx-auto block w-full ${className}`} role="group" aria-label="Edificio, un recuadro por departamento">
      <defs><pattern id="franjas" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="16" height="16" fill="#fff" /><rect width="8" height="16" fill="var(--color-bloqueado)" /></pattern></defs>
        {Array.from({ length: n * 2 + 1 }, (_, j) => <path key={j} d={`M${X0 + DX + (j * w) / 2} ${FIERRO}v${-FIERRO + 2}M${X0 + (j * w) / 2} ${techo}v${-FIERRO + 3}`} stroke="var(--color-noche-4)" strokeWidth="1.5" />)}
        <path d={`M${X0} ${techo}l${DX} ${-DY}h${frente}l${-DX} ${DY}z`} fill="#d5def2" />
        <path d={`M${xR} ${techo}l${DX} ${-DY}V${suelo - DY}l${-DX} ${DY}z`} fill="#a9b9df" />
        {pisos.map(([piso, lotes], i) => {
          const y = techo + i * paso + LOSA
          return (
            <g key={piso}>
              <path d={`M${xR} ${y - LOSA}l${DX} ${-DY}v${LOSA}l${-DX} ${DY}z`} fill="#8d9fcd" />
              <text transform={`matrix(1 ${-DY / DX} 0 1 ${xR} ${y + ALTO})`} x={DX / 2} y={-ALTO / 2 + 10} fontSize="26" fontWeight="600" textAnchor="middle" fill="var(--color-noche)"><title>Piso {piso}</title>{piso}</text>
              <rect x={X0} y={y - LOSA} width={frente} height={LOSA + ALTO} fill="var(--color-losa)" />
              {lotes.map((l, j) => <Departamento key={l} d={por.get(l)!} x={X0 + j * w} y={y} w={w} elegido={l === elegido} marca={marcados.includes(l) ? marca : undefined} alElegir={alElegir} />)}
            </g>
          )
        })}
        <rect x={X0} y={suelo - LOSA} width={frente} height={LOSA} fill="var(--color-losa)" />
        <path d={`M${X0 - 3} ${suelo}H${xR + DX + 5}`} stroke="var(--color-noche-4)" strokeWidth="2" />
        {Array.from({ length: Math.floor((xR + DX) / 12) }, (_, j) => <path key={j} d={`M${j * 12 + 10} ${suelo + 2}l-7 8`} stroke="var(--color-noche-3)" />)}
    </svg>
  )
}

/** Edificio en miniatura para la lista de obras. */
export function Mini({ deptos }: { deptos: T['Casilla'][] }) {
  const pisos = porPiso(deptos), por = new Map(deptos.map((d) => [d.lote, d]))
  const n = Math.max(...pisos.map(([, l]) => l.length)), w = 72 / n, h = 11, b = pisos.length * h + 9
  const tinta = { stroke: 'var(--color-losa)', strokeWidth: 1.2 }
  return (
    <svg viewBox={`0 0 88 ${b + 2}`} className="block max-h-[70px] w-[88px]" aria-hidden="true">
      <path d={`M1 9l13-8h72l-13 8zM73 9l13-8V${b - 8}l-13 8z`} fill="var(--color-muro)" {...tinta} strokeLinejoin="round" />
      {pisos.flatMap(([piso, lotes], i) => lotes.map((l, j) => {
        const { estado, pct } = por.get(l)!
        return (
          <g key={piso + l}>
            <rect x={1 + j * w} y={9 + i * h} width={w} height={h} fill="#fff" />
            {estado !== 'pendiente' && <rect x={1 + j * w} y={9 + i * h} width={estado === 'bloqueado' ? w : (w * pct) / 100} height={h} fill={ESTADO[estado].color} />}
            <rect x={1 + j * w} y={9 + i * h} width={w} height={h} fill="none" {...tinta} />
          </g>
        )
      }))}
    </svg>
  )
}

export function Leyenda({ noche }: { noche?: boolean }) {
  return (
    <ul className={`flex flex-wrap gap-x-5 gap-y-1.5 text-chico ${noche ? 'text-noche-4' : 'text-tinta-2'}`}>
      {Object.values(ESTADO).map((e) => (
        <li key={e.nombre} className="flex items-center gap-2"><span style={{ color: noche ? e.noche : e.color }}><Icono n={e.icono} /></span>{e.nombre}</li>
      ))}
    </ul>
  )
}
