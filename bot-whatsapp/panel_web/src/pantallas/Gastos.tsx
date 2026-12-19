import { asignarGasto, descartarRepetida, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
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
            <p className="mt-2 text-acero-2">Las boletas que tu equipo manda por WhatsApp. Las repetidas no se suman.</p>
            <div className="mt-6 bg-acero p-6 text-blanco">
              <p>Total gastado</p><p className="cifra text-cifra">{pesos(g.total)}</p>
              {avisos.length > 0 && <p className="mt-1 text-respaldo">Por revisar: {avisos.join(' y ')}.</p>}
            </div>
            <div className="mt-7 grid grid-cols-2 items-start gap-7 max-md:grid-cols-1">
              <Totales titulo="Por obra" filas={g.por_obra} />
              <Totales titulo="En qué se gastó" filas={g.por_categoria} />
            </div>
            <h2 className="mt-11 mb-3.5">Boletas</h2>
            {!g.boletas.length && <p className="text-acero-2">Todavía no hay boletas. Cuando alguien mande una foto por WhatsApp, aparece aquí.</p>}
            <ul className="divide-y divide-linea">{g.boletas.toSorted((a, b) => dudosa(b) - dudosa(a)).map((b) => (
              <li key={b.id} className={`grid grid-cols-[84px_minmax(0,1fr)_260px] items-start gap-x-6 gap-y-3 bg-blanco px-[22px] py-5 max-md:grid-cols-[84px_minmax(0,1fr)] ${dudosa(b) ? 'border-l-8 border-l-respaldo' : ''}`}>
                {b.foto
                  ? <a href={b.foto} target="_blank" rel="noreferrer"><img src={b.foto} alt={`Boleta de ${b.comercio}`} className="h-[104px] w-full border border-linea object-cover object-top" loading="lazy" /></a>
                  : <span className="flex h-[104px] items-center justify-center bg-hormigon text-center text-chico leading-tight text-acero-2">{b.dictado ? 'Dictada por audio' : 'Sin foto'}</span>}
                <div>
                  <h3>{b.comercio}</h3>
                  <p className="cifra text-h2">{b.total == null ? 'Sin monto' : pesos(b.total)}</p>
                  <p className="text-chico text-acero-2">{b.categoria}. {b.quien}, {dia(b.fecha.slice(0, 10))}.{b.folio && ` Folio ${b.folio}.`}</p>
                  {b.dictado && <p className="text-chico">«{b.dictado}»</p>}
                  {b.repetida_de != null && <p className="mt-2 w-fit bg-respaldo-c px-3 py-1 font-semibold">Repetida. Es la misma boleta N° {b.repetida_de}, no se suma.</p>}
                  {b.repetida_de != null && <button type="button" className="boton mt-2.5" disabled={accion.isPending} onClick={() => accion.mutate(descartarRepetida(b.id))}>Descartar la repetida</button>}
                </div>
                <label className="max-md:col-span-full">{b.obra ? 'Obra' : <strong>¿De qué obra es?</strong>}
                  <select value={b.obra ?? ''} disabled={accion.isPending} onChange={(e) => accion.mutate(asignarGasto(b, e.target.value || null))}>
                    <option value="">Sin obra</option>{g.obras.map((o) => <option key={o.codigo} value={o.codigo}>{o.nombre}</option>)}
                  </select>
                </label>
              </li>
            ))}</ul>
          </>
        )
      }}
    </Con>
  )
}

function Totales({ titulo, filas }: { titulo: string; filas: T['TotalPor'][] }) {
  return (
    <section className="bg-blanco p-6">
      <h2>{titulo}</h2>
      {filas.length ? <table className="cuenta mt-3"><tbody>{filas.map((f) => <tr key={f.clave}><td>{f.nombre}<span className="block text-chico text-acero-2">{plural(f.cantidad, 'boleta', 'boletas')}</span></td><td>{pesos(f.total)}</td></tr>)}</tbody></table>
        : <p className="mt-3 text-acero-2">Sin gastos todavía.</p>}
    </section>
  )
}
