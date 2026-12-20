import { Link } from 'react-router'
import type { T } from '../api'
import { PLAZO } from '../estados'
import { dia, pct, pesos, terminoHablado } from '../formato'
import { Mini } from './Edificio'
import { Etiqueta } from './Etiqueta'

export function Avance({ hecho, debe, noche }: { hecho: number; debe: number; noche?: boolean }) {
  return (
    <span className={`relative my-2.5 block h-2 rounded-full ${noche ? 'bg-noche-2' : 'bg-muro'}`} aria-hidden="true">
      <b className={`absolute inset-y-0 left-0 rounded-full transition-[width] duration-700 ${noche ? 'bg-blanco' : 'bg-cobalto'}`} style={{ width: `${hecho}%` }} />
      <u className="absolute -top-1.5 -bottom-1.5 w-1 rounded-full bg-tinta" style={{ left: `calc(${debe}% - 2px)` }} />
    </span>
  )
}

const COLUMNAS = 'grid grid-cols-[88px_minmax(0,1.15fr)_minmax(0,1.5fr)_150px_120px_130px] items-center gap-x-7 px-6 max-lg:grid-cols-[88px_minmax(0,1fr)_minmax(0,1.1fr)_150px_120px] max-md:grid-cols-[88px_minmax(0,1fr)] max-md:gap-x-5 max-sm:px-4'

export function MisObras({ obras, titulo }: { obras: T['ObraBreve'][]; titulo?: string }) {
  return (
    <section className="panel">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 px-6 pt-5 pb-3 max-sm:px-4">
        {titulo && <h2>{titulo}</h2>}
        <p className="text-chico text-tinta-2"><i className="mr-2 inline-block h-4 w-1 rounded-full bg-tinta align-[-3px]" />Dónde debería ir hoy</p>
      </div>
      <div className={`${COLUMNAS} border-t border-linea py-2 text-chico text-tinta-2 max-md:hidden`} aria-hidden="true">
        <span className="col-span-2">Obra</span><span>Avance</span><span>Plazo</span><span>Corte</span><span className="text-right max-lg:hidden">Por cobrar</span>
      </div>
      <ul>
        {obras.map((o) => (
          <li key={o.codigo}>
            <Link to={`/obras/${o.codigo}`} className={`${COLUMNAS} gap-y-1 border-t border-linea py-4 hover:bg-porcelana`}>
              <Mini deptos={o.departamentos} />
              <h3>{o.nombre}</h3>
              <span className="max-md:col-span-full"><Avance hecho={o.avance_pct} debe={o.esperado_pct} /><span className="text-chico"><strong>{pct(o.avance_pct)} hecho</strong><span className="text-tinta-2">, debería ir en {pct(o.esperado_pct)}</span></span></span>
              <span className="max-md:col-span-full max-md:flex max-md:flex-wrap max-md:items-center max-md:gap-x-3"><Etiqueta tono={PLAZO[o.plazo].tono} icono={PLAZO[o.plazo].icono}>{PLAZO[o.plazo].nombre}</Etiqueta><span className="mt-1 block text-chico text-tinta-2 md:hidden">{terminoHablado(o.termino)}</span></span>
              <span className="first-letter:uppercase max-md:hidden">{dia(o.fecha_corte)}</span>
              <span className="text-right font-semibold tabular-nums max-lg:hidden">{pesos(o.listo)}</span>
              <span className="text-chico text-tinta-2 md:hidden max-md:col-span-full">Corte {dia(o.fecha_corte)}, {pesos(o.listo)} por cobrar</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}
