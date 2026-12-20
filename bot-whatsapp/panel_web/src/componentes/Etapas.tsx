import type { T } from '../api'
import { Cadena } from './Cadena'

const COLOR = { hecha: 'var(--color-reconocido)', ahora: 'var(--color-cobalto)', falta: 'var(--color-losa)' }

export function Etapas({ etapas }: { etapas: T['Etapa'][] }) {
  return (
    <Cadena className="my-7 max-sm:my-5" eslabones={etapas.map((e) => ({
      clave: e.nombre, color: COLOR[e.estado], ahora: e.estado === 'ahora',
      contenido: (
        <p className={`leading-tight max-sm:flex max-sm:justify-between max-sm:gap-3 ${e.estado === 'falta' ? 'text-tinta-2' : ''}`}>
          <span className={e.estado === 'ahora' ? 'font-semibold' : ''}>{e.nombre}</span>
          <span className="block text-chico text-tinta-2 sm:mt-0.5">{e.detalle}</span>
        </p>
      ),
    }))} />
  )
}
