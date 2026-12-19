import { asignarGasto, descartarRepetida, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Icono } from '../componentes/Icono'
import { dia, pesos, plural } from '../formato'

export function Gastos() {
  const accion = useAccion()
  return (
    <Con datos={useDatos<T['Gastos']>('/gastos')}>
      {(g) => {
        const dudosa = (b: T['Boleta']) => Number(b.repetida_de != null || !b.obra)
        const avisos = [g.sin_obra && `${plural(g.sin_obra, 'boleta', 'boletas')} sin obra`, g.repetidas && plural(g.repetidas, 'repetida', 'repetidas')].filter(Boolean)
        return (
          <>
            <h1>Gastos</h1>
            <p className="mt-1.5 mb-6 text-acero-2">Las boletas que tu equipo manda por WhatsApp. Las repetidas no se suman.</p>
            <div className="panel grid grid-cols-[minmax(0,.8fr)_minmax(0,1fr)_minmax(0,1fr)] divide-x divide-linea max-md:grid-cols-1 max-md:divide-x-0 max-md:divide-y">
              <section className="p-6 max-sm:p-5">
                <h2>Total gastado</h2><p className="cifra mt-3 text-[40px]">{pesos(g.total)}</p>
                {avisos.length > 0 && <p className="mt-4 w-fit bg-respaldo-c px-3 py-2"><strong>Por revisar:</strong> {avisos.join(' y ')}.</p>}
              </section>
              <Totales titulo="Por obra" filas={g.por_obra} />
              <Totales titulo="En qué se gastó" filas={g.por_categoria} />
            </div>
            <section className="panel mt-6">
              <h2 className="px-6 pt-5 pb-3 max-sm:px-4">Boletas</h2>
              {!g.boletas.length && <p className="border-t border-linea px-6 py-6 text-acero-2">Todavía no hay boletas. Cuando alguien mande una foto por WhatsApp, aparece aquí.</p>}
              <ul className="divide-y divide-linea border-t border-linea">{g.boletas.toSorted((a, b) => dudosa(b) - dudosa(a)).map((b) => (
                <li key={b.id} className="grid grid-cols-[60px_minmax(0,1fr)_auto_230px] items-center gap-x-5 gap-y-2.5 px-6 py-3.5 max-md:grid-cols-[60px_minmax(0,1fr)_auto] max-sm:grid-cols-[60px_minmax(0,1fr)] max-sm:px-4">
                  {b.foto
                    ? <a href={b.foto} target="_blank" rel="noreferrer"><img src={b.foto} alt={`Boleta de ${b.comercio}`} className="h-[68px] w-full border border-linea object-cover object-top" loading="lazy" /></a>
                    : <span className="grid h-[68px] place-items-center bg-muro text-acero-2" title={b.dictado ? 'Dictada por audio' : 'Sin foto'}><Icono n={b.dictado ? 'audio' : 'boleta'} className="size-6" /></span>}
                  <div className="min-w-0">
                    <h3 className="leading-snug">{b.comercio}</h3>
                    <p className="text-chico leading-snug text-acero-2">{b.categoria}. {b.quien}, {dia(b.fecha.slice(0, 10))}.{b.folio && ` Folio ${b.folio}.`}</p>
                    {b.dictado && <p className="text-chico">«{b.dictado}»</p>}
                    {b.repetida_de != null && <p className="mt-1.5 flex flex-wrap items-center gap-x-3"><span className="bg-respaldo-c px-2 py-0.5 text-chico font-semibold">Repetida, es la misma N° {b.repetida_de}</span>
                      <button type="button" className="min-h-[44px] text-left font-semibold underline underline-offset-4" disabled={accion.isPending} onClick={() => accion.mutate(descartarRepetida(b.id))}>Descartar la repetida</button></p>}
                  </div>
                  <p className={`cifra text-right text-[20px] max-sm:col-start-2 max-sm:-mt-1 max-sm:text-left ${b.repetida_de != null ? 'text-acero-2 line-through' : ''}`}>{b.total == null ? 'Sin monto' : pesos(b.total)}</p>
                  <label className="max-md:col-span-full"><span className={b.obra ? 'sr-only' : 'mb-1 block text-chico font-semibold'}>{b.obra ? 'Obra' : '¿De qué obra es?'}</span>
                    <select value={b.obra ?? ''} disabled={accion.isPending} onChange={(e) => accion.mutate(asignarGasto(b, e.target.value || null))} className={b.obra ? '' : 'border-respaldo! bg-respaldo-c!'}>
                      <option value="">Sin obra</option>{g.obras.map((o) => <option key={o.codigo} value={o.codigo}>{o.nombre}</option>)}
                    </select>
                  </label>
                </li>
              ))}</ul>
            </section>
          </>
        )
      }}
    </Con>
  )
}

function Totales({ titulo, filas }: { titulo: string; filas: T['TotalPor'][] }) {
  const mayor = Math.max(1, ...filas.map((f) => f.total))
  return (
    <section className="p-6 max-sm:p-5">
      <h2>{titulo}</h2>
      {filas.length ? <ul className="mt-3 grid gap-3">{filas.map((f) => (
        <li key={f.clave}><p className="flex justify-between gap-3 leading-snug"><span>{f.nombre}</span><span className="font-semibold tabular-nums">{pesos(f.total)}</span></p>
          <span className="mt-1 block h-1.5 bg-muro" aria-hidden="true"><b className="block h-full bg-acero" style={{ width: `${(f.total * 100) / mayor}%` }} /></span></li>
      ))}</ul> : <p className="mt-3 text-acero-2">Sin gastos todavía.</p>}
    </section>
  )
}
