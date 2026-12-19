import { Link } from 'react-router'
import { pasarAnterior, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Frenados } from '../componentes/Cuenta'
import { Etiqueta } from '../componentes/Etiqueta'
import { Plata } from '../componentes/Plata'
import { COBRO } from '../estados'
import { corteHablado, momento, pesos } from '../formato'

export function Cobros() {
  const accion = useAccion()
  return (
    <Con datos={useDatos<T['Cobros']>('/cobros')}>
      {(c) => {
        const primero = c.obras.find((o) => o.estado === 'por_preparar' && o.neto > 0)?.obra
        const suma = (filas: { neto: number; estado: string }[]) => filas.reduce((t, f) => t + (f.estado === 'pagado' ? f.neto : 0), 0)
        return (
          <>
            <h1>Cobros</h1>
            <p className="mt-1.5 mb-6 text-acero-2">Catena deja el cobro preparado. Tú lo revisas, lo apruebas y lo presentas a la constructora.</p>
            <Plata trabado={c.obras.reduce((t, o) => t + o.trabado, 0)} listo={c.listo} esperando={c.esperando_pago} pagado={suma(c.anteriores) + suma(c.obras)} />
            <Frenados frenados={c.obras.flatMap((o) => o.frenados)} />
            <section className="panel mt-6">
              <h2 className="px-6 pt-5 pb-3 max-sm:px-4">Cobros de este corte</h2>
              <ul className="divide-y divide-linea border-t border-linea">{c.obras.map((o) => (
                <li key={o.obra} className="grid grid-cols-[minmax(0,1fr)_auto_auto_150px] items-center gap-x-7 gap-y-2 px-6 py-4 max-md:grid-cols-[minmax(0,1fr)_auto] max-sm:px-4">
                  <div><h3>{o.nombre}</h3><p className="text-acero-2">{corteHablado(o.corte.fecha)}.{o.trabado > 0 && ` Con los respaldos que faltan sumas ${pesos(o.trabado)}.`}</p></div>
                  <span className="max-md:order-3"><Etiqueta tono={COBRO[o.estado].tono} icono={COBRO[o.estado].icono}>{COBRO[o.estado].nombre}</Etiqueta></span>
                  <p className="cifra text-[26px] max-sm:text-[22px]">{pesos(o.neto)}</p>
                  <Link to={`/cobros/${o.obra}`} className={`boton max-md:order-4 max-sm:col-span-full ${o.obra === primero ? 'boton-fuerte' : ''}`}>{o.id ? 'Ver cobro' : 'Revisar cobro'}</Link>
                </li>
              ))}</ul>
            </section>
            {c.anteriores.length > 0 && (
              <section className="panel mt-6">
                <h2 className="px-6 pt-5 pb-3 max-sm:px-4">Cobros anteriores</h2>
                <ul className="divide-y divide-linea border-t border-linea">{c.anteriores.map((a) => {
                  const paso = a.estado === 'aprobado' ? 'facturado' : a.estado === 'facturado' ? 'pagado' : null
                  return (
                    <li key={a.id} className="grid min-h-[76px] grid-cols-[minmax(0,1fr)_auto_auto_150px] items-center gap-x-7 gap-y-2 px-6 py-3 max-md:grid-cols-[minmax(0,1fr)_auto] max-sm:px-4">
                      <p><strong>{a.nombre}</strong>, {a.corte}<span className="block text-chico text-acero-2">{COBRO[a.estado].nombre} {momento(a.actualizado_en)}</span></p>
                      <span className="max-md:hidden">{a.estado !== 'pagado' && <Etiqueta tono="ejecucion" icono="reloj">Todavía no te pagan</Etiqueta>}</span>
                      <span className="font-semibold tabular-nums">{pesos(a.neto)}</span>
                      {paso && <button type="button" className="boton max-md:col-span-full" disabled={accion.isPending} onClick={() => accion.mutate(pasarAnterior(a, paso))}>{COBRO[paso].boton}</button>}
                    </li>
                  )
                })}</ul>
              </section>
            )}
          </>
        )
      }}
    </Con>
  )
}
