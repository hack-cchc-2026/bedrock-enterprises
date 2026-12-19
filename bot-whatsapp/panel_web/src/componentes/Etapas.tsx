import type { T } from '../api'

const TONO = {
  hecha: 'border-acero text-acero',
  ahora: 'border-cono text-acero font-semibold',
  falta: 'border-losa text-acero-2',
}

export function Etapas({ etapas }: { etapas: T['Etapa'][] }) {
  return (
    <ol className="mt-6 mb-8 grid grid-cols-[repeat(var(--n),1fr)] gap-1 max-sm:grid-cols-1 max-sm:gap-0" style={{ '--n': etapas.length }}>
      {etapas.map((e) => (
        <li key={e.nombre} aria-current={e.estado === 'ahora' ? 'step' : undefined}
          className={`border-t-8 pt-2.5 leading-tight max-sm:flex max-sm:justify-between max-sm:gap-3 max-sm:border-t-0 max-sm:border-l-8 max-sm:px-3.5 max-sm:py-2 ${TONO[e.estado]}`}>
          {e.nombre}<span className="block text-chico font-normal">{e.detalle}</span>
        </li>
      ))}
    </ol>
  )
}
