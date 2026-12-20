import { aplicarMedida, useAccion, useDatos, type T } from '../api'
import { fechaCorta, pesos } from '../formato'
import { Icono } from './Icono'

export const gana = (n: number) => (n < 0 ? `pierde ${pesos(-n)}` : `gana ${pesos(n)}`)

/** Lo que más conviene mirando todas las obras juntas. Lo calcula el servidor; aquí solo se muestra y se aplica. */
export function Conviene() {
  const { data } = useDatos<T['Recomendaciones']>('/recomendaciones', 20000)
  const accion = useAccion()
  if (!data || data.comparables < 1) return null
  return (
    <section className="panel">
      <div className="flex min-h-[68px] items-center gap-3 px-6 max-sm:px-4"><Icono n="idea" className="size-6" /><h2>Lo que más te conviene</h2></div>
      {data.lista.length ? (
        <ul className="divide-y divide-linea border-t border-linea">{data.lista.map((r) => (
          <li key={r.que} className="px-6 py-5 max-sm:px-4">
            <div>
              <h3>{r.que}</h3>
              <ul className="mt-2 grid gap-1">{r.obras.filter((o) => o.antes !== o.despues || o.termino_antes !== o.termino_despues).map((o) => (
                <li key={o.obra}>{o.obra}: hoy {gana(o.antes)}, con el cambio <strong>{gana(o.despues)}</strong>{o.termino_antes !== o.termino_despues && <>. Terminaría el <strong>{fechaCorta(o.termino_despues)}</strong>, no el {fechaCorta(o.termino_antes)}</>}</li>
              ))}</ul>
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <p className="cifra text-h2 text-listo">{pesos(r.mejora)} más</p>
              {r.id !== null && <button type="button" className="boton" disabled={accion.isPending} onClick={() => accion.mutate(aplicarMedida(r.id!))}>Hacer ese cambio</button>}
            </div>
          </li>
        ))}</ul>
      ) : <p className="px-6 pb-5 max-sm:px-4">{data.nota}</p>}
    </section>
  )
}
