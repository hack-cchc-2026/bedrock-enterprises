import { ESTADO, palabra } from '../estados'
import type { T } from '../api'
import { Icono } from './Icono'
import { Palmetas } from './Palmetas'

export function Departamento({ d, elegido, alElegir }: { d: T['Casilla']; elegido: boolean; alElegir?: (lote: string) => void }) {
  return (
    <button type="button" aria-pressed={elegido} disabled={!alElegir} onClick={() => alElegir?.(d.lote)}
      className="flex min-w-0 flex-col gap-1.5 rounded-[3px] border-3 border-transparent bg-blanco px-2.5 pt-2.5 pb-2 text-left disabled:opacity-100 aria-pressed:border-acero max-sm:px-1.5 max-sm:pt-2 max-sm:pb-1.5">
      <strong className="cifra text-[28px] leading-none max-sm:text-[24px]">{d.lote}</strong>
      <span className="flex min-h-[39px] gap-1.5 text-chico leading-[1.2] max-sm:min-h-0">
        <Icono n={ESTADO[d.estado].icono} className="size-[1.15em] max-sm:size-6" />
        <span className="max-sm:sr-only">{palabra(d)}</span>
      </span>
      <Palmetas pct={d.pct} estado={d.estado} />
    </button>
  )
}
