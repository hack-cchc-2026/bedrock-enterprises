import { ESTADO, porPiso } from '../estados'
import type { T } from '../api'
import { Departamento } from './Departamento'
import { Icono } from './Icono'

export function Edificio({ deptos, elegido, alElegir }: { deptos: T['Casilla'][]; elegido?: string; alElegir?: (lote: string) => void }) {
  const por = new Map(deptos.map((d) => [d.lote, d]))
  return (
    <div className="border-t-10 border-b-14 border-t-losa border-b-acero bg-muro px-2 max-sm:px-[5px]">
      {porPiso(deptos).map(([piso, lotes], i) => (
        <div key={piso} style={{ '--n': lotes.length }}
          className={`grid grid-cols-[62px_repeat(var(--n),minmax(0,1fr))] items-stretch gap-2 py-2 max-sm:grid-cols-[repeat(var(--n),minmax(0,1fr))] max-sm:gap-[5px] ${i ? 'border-t-10 border-losa' : ''}`}>
          <span className="self-center font-titulo leading-[1.1] font-semibold max-sm:col-span-full">Piso {piso}</span>
          {lotes.map((l) => <Departamento key={l} d={por.get(l)!} elegido={l === elegido} alElegir={alElegir} />)}
        </div>
      ))}
    </div>
  )
}

/** Edificio en miniatura para la lista de obras. */
export function Mini({ deptos }: { deptos: T['Casilla'][] }) {
  const por = new Map(deptos.map((d) => [d.lote, d]))
  return (
    <span className="grid gap-[3px] border-b-4 border-acero" aria-hidden="true">
      {porPiso(deptos).map(([piso, lotes]) => (
        <span key={piso} className="grid auto-cols-fr grid-flow-col gap-[3px]">
          {lotes.map((l) => {
            const { estado, pct } = por.get(l)!
            return <i key={l} className="h-3.5 bg-blanco shadow-[inset_0_0_0_1.5px_var(--color-losa)]" style={
              estado === 'pendiente' ? undefined
                : estado === 'bloqueado' ? { boxShadow: 'inset 0 0 0 3px var(--color-bloqueado)' }
                  : { background: `linear-gradient(90deg,${ESTADO[estado].color} ${pct}%,#fff 0)` }} />
          })}
        </span>
      ))}
    </span>
  )
}

export function Leyenda() {
  return (
    <ul className="mt-3.5 flex flex-wrap gap-x-[18px] gap-y-2 text-chico">
      {Object.values(ESTADO).map((e) => (
        <li key={e.nombre} className="flex items-center gap-[7px]">
          <i className="inline-block size-[18px] rounded-[2px]" style={{ background: e.icono === 'alto' ? '#fff' : e.relleno, boxShadow: `inset 0 0 0 2px ${e.color}` }} />
          <Icono n={e.icono} />{e.nombre}
        </li>
      ))}
    </ul>
  )
}
