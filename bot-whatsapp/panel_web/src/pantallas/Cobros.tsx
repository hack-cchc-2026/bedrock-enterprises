import { Link } from 'react-router'
import { useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Frenados } from '../componentes/Cuenta'
import { Etiqueta } from '../componentes/Etiqueta'
import { COBRO } from '../estados'
import { corteHablado, momento, pesos } from '../formato'

export function Cobros() {
  return (
    <Con datos={useDatos<T['Cobros']>('/cobros')}>
      {(c) => {
        const primero = c.obras.find((o) => o.estado === 'por_preparar' && o.neto > 0)?.obra
        return (
          <>
            <h1>Cobros</h1>
            <p className="mt-2 text-acero-2">BedRock deja el cobro preparado. Tú lo revisas, lo apruebas y lo presentas a la constructora.</p>
            <div className="mt-6 grid grid-cols-2 gap-6 bg-acero p-6 text-blanco max-sm:grid-cols-1 max-sm:gap-4">
              <div><p>Listo para cobrar</p><p className="cifra text-cifra">{pesos(c.listo)}</p></div>
              <div><p>Esperando pago</p><p className="cifra text-cifra">{pesos(c.esperando_pago)}</p></div>
            </div>
            <Frenados frenados={c.obras.flatMap((o) => o.frenados)} />
            <ul className="mt-6 divide-y divide-linea">{c.obras.map((o) => (
              <li key={o.obra} className="grid grid-cols-[minmax(0,1fr)_auto_auto] items-center gap-x-7 gap-y-2 bg-blanco px-[22px] py-5 max-md:grid-cols-1">
                <div>
                  <h3>{o.nombre}</h3>
                  <p className="my-2"><Etiqueta tono={COBRO[o.estado].tono} icono={COBRO[o.estado].icono}>{COBRO[o.estado].nombre}</Etiqueta></p>
                  <p className="text-acero-2">{corteHablado(o.corte.fecha)}.{o.trabado > 0 && ` Con los respaldos que faltan sumas ${pesos(o.trabado)}.`}</p>
                </div>
                <p className="cifra text-[34px]">{pesos(o.neto)}</p>
                <Link to={`/cobros/${o.obra}`} className={`boton ${o.obra === primero ? 'boton-fuerte' : ''}`}>{o.id ? 'Ver cobro' : 'Revisar cobro'}</Link>
              </li>
            ))}</ul>
            {c.anteriores.length > 0 && (
              <section className="mt-11 bg-blanco p-6">
                <h2>Cobros anteriores</h2>
                <table className="cuenta mt-3"><tbody>{c.anteriores.map((a) => (
                  <tr key={a.id}><td><strong>{a.nombre}</strong>, {a.corte}<span className="block text-chico text-acero-2">{COBRO[a.estado].nombre} {momento(a.actualizado_en)}</span></td><td>{pesos(a.neto)}</td></tr>
                ))}</tbody></table>
              </section>
            )}
          </>
        )
      }}
    </Con>
  )
}
