import { Link } from 'react-router'
import type { T } from '../api'
import { PLAZO } from '../estados'
import { corteHablado, pct, terminoHablado } from '../formato'
import { Mini } from './Edificio'
import { Etiqueta } from './Etiqueta'

export function Avance({ hecho, debe }: { hecho: number; debe: number }) {
  return (
    <span className="relative mt-3 mb-2 block h-4 bg-muro" aria-hidden="true">
      <b className="absolute inset-y-0 left-0 bg-acero" style={{ width: `${hecho}%` }} />
      <u className="absolute -top-1.5 -bottom-1.5 w-1 bg-cono shadow-[0_0_0_2px_#fff]" style={{ left: `calc(${debe}% - 2px)` }} />
    </span>
  )
}

export function MisObras({ obras }: { obras: T['ObraBreve'][] }) {
  return (
    <>
      <p className="mt-1.5 mb-3.5 text-acero-2">La marca naranja muestra dónde debería ir cada obra hoy.</p>
      <ul className="divide-y divide-linea">
        {obras.map((o) => (
          <li key={o.codigo}>
            <Link to={`/obras/${o.codigo}`} className="grid grid-cols-[104px_minmax(0,1fr)_250px] items-center gap-[26px] bg-blanco px-[22px] py-5 hover:bg-[#f8f9fa] max-md:grid-cols-[84px_minmax(0,1fr)] max-md:gap-4">
              <Mini deptos={o.departamentos} />
              <div>
                <h3>{o.nombre}</h3>
                <Avance hecho={o.avance_pct} debe={o.esperado_pct} />
                <span className="text-chico"><strong>{pct(o.avance_pct)} hecho.</strong> Debería ir en {pct(o.esperado_pct)}.</span>
              </div>
              <span className="max-md:col-span-full">
                <Etiqueta tono={PLAZO[o.plazo].tono} icono={PLAZO[o.plazo].icono}>{PLAZO[o.plazo].nombre}</Etiqueta>
                <span className="mt-2 block text-chico text-acero-2">{corteHablado(o.fecha_corte)}<br />{terminoHablado(o.termino)}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
