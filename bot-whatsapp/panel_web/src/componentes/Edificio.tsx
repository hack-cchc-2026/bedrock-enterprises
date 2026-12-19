import { ESTADO, porPiso } from '../estados'
import type { T } from '../api'
import { ALTO, Departamento } from './Departamento'
import { Icono } from './Icono'

const LOSA = 7, DX = 44, DY = 24, FIERRO = 12, X0 = 3
const ancho = (n: number) => (n <= 2 ? 168 : n === 3 ? 128 : 100)

/** El edificio como dibujo técnico: fachada de frente, techo y costado en perspectiva. */
export function Edificio({ deptos, elegido, alElegir, className = 'max-h-[560px]' }: { deptos: T['Casilla'][]; elegido?: string; alElegir?: (lote: string) => void; className?: string }) {
  const por = new Map(deptos.map((d) => [d.lote, d]))
  const pisos = porPiso(deptos)
  const n = Math.max(...pisos.map(([, l]) => l.length)), w = ancho(n), frente = n * w
  const techo = FIERRO + DY, xR = X0 + frente, paso = ALTO + LOSA
  const suelo = techo + pisos.length * paso + LOSA
  const linea = { stroke: 'var(--color-veta)', strokeWidth: 1 }
  return (
    <svg viewBox={`0 0 ${xR + DX + 5} ${suelo + 13}`} className={`mx-auto block w-full font-plano ${className}`} role="group" aria-label="Edificio, un recuadro por departamento">
      {Array.from({ length: n * 2 + 1 }, (_, j) => <path key={j} d={`M${X0 + DX + (j * w) / 2} ${FIERRO}v${-FIERRO + 2}M${X0 + (j * w) / 2} ${techo}v${-FIERRO + 3}`} {...linea} />)}
      <path d={`M${X0} ${techo}l${DX} ${-DY}h${frente}l${-DX} ${DY}z`} fill="#12343700" {...linea} />
      {Array.from({ length: n - 1 }, (_, j) => <path key={j} d={`M${X0 + (j + 1) * w} ${techo}l${DX} ${-DY}`} {...linea} />)}
      <path d={`M${xR} ${techo}l${DX} ${-DY}V${suelo - DY}l${-DX} ${DY}z`} fill="#0c2326" {...linea} />
      {pisos.map(([piso, lotes], i) => {
        const y = techo + i * paso + LOSA
        return (
          <g key={piso}>
            <path d={`M${xR} ${y}l${DX} ${-DY}M${xR} ${y - LOSA}l${DX} ${-DY}`} {...linea} />
            <text transform={`matrix(1 ${-DY / DX} 0 1 ${xR} ${y + ALTO})`} x={DX / 2} y={-ALTO / 2 + 10} fontSize="28" fontWeight="600" textAnchor="middle" fill="var(--color-niebla)"><title>Piso {piso}</title>{piso}</text>
            <rect x={X0} y={y - LOSA} width={frente} height={LOSA} fill="var(--color-veta)" />
            {lotes.map((l, j) => <Departamento key={l} d={por.get(l)!} x={X0 + j * w} y={y} w={w} elegido={l === elegido} alElegir={alElegir} />)}
          </g>
        )
      })}
      <path d={`M0 ${suelo}H${xR + DX + 5}`} stroke="var(--color-niebla)" strokeWidth="2" />
      {Array.from({ length: Math.floor((xR + DX) / 12) }, (_, j) => <path key={j} d={`M${j * 12 + 10} ${suelo + 2}l-7 8`} {...linea} />)}
    </svg>
  )
}

/** Edificio en miniatura para la lista de obras. */
export function Mini({ deptos }: { deptos: T['Casilla'][] }) {
  const pisos = porPiso(deptos), por = new Map(deptos.map((d) => [d.lote, d]))
  const n = Math.max(...pisos.map(([, l]) => l.length)), w = 72 / n, h = 11, b = pisos.length * h + 9
  const tinta = { stroke: 'var(--color-acero)', strokeWidth: 1.2 }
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
    <ul className={`flex flex-wrap gap-x-5 gap-y-1.5 text-chico ${noche ? 'text-niebla' : 'text-acero-2'}`}>
      {Object.values(ESTADO).map((e) => (
        <li key={e.nombre} className="flex items-center gap-2"><span style={{ color: noche ? e.noche : e.color }}><Icono n={e.icono} /></span>{e.nombre}</li>
      ))}
    </ul>
  )
}
