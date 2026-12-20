import { useState } from 'react'
import { esperar, useAccion, type T } from '../api'
import { fechaCorta, metros, momento, plural } from '../formato'

export function Cuadrilla({ o }: { o: T['Obra'] }) {
  const c = o.cuadrilla
  const d = Math.abs(c.desfase ?? 0)
  return (
    <section className="panel mt-6">
      <div className="px-6 pt-5 pb-4 max-sm:px-4"><h2>Cuadrilla</h2><p className="mt-1 text-acero-2">Cuántos m² esperas que instale cada uno por día, de lunes a viernes.</p></div>
      <ul className="divide-y divide-linea border-y border-linea">{c.personas.map((p) => <Persona key={p.id} obra={o.codigo} p={p} />)}</ul>
      <div className="px-6 py-5 max-sm:px-4">
        {c.m2_dia > 0
          ? <p>Entre todos, <strong>{metros(c.m2_dia)} por día</strong>.{c.termino && <> Si cumplen, terminan el <strong>{fechaCorta(c.termino)}</strong>, {d ? `${plural(d, 'día', 'días')} ${c.desfase! > 0 ? 'después' : 'antes'} de lo pactado` : 'justo en la fecha pactada'}.</>}</p>
          : <p>Anota cuánto avanza cada maestro y Catena calcula cuándo terminan.</p>}
        {c.m2_dia > 0 && o.ritmo.m2_dia !== null && <p className="mt-1 text-acero-2">Hasta ahora la cuadrilla lleva {metros(o.ritmo.m2_dia)} por día.</p>}
      </div>
    </section>
  )
}

function Persona({ obra, p }: { obra: string; p: T['Integrante'] }) {
  const accion = useAccion()
  const [valor, poner] = useState<string | null>(null)
  const numero = Number(valor?.replace(',', '.'))
  const sirve = !!valor?.trim() && numero >= 0 && numero <= 100
  return (
    <li className="grid grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_auto] items-center gap-x-6 gap-y-1 px-6 py-3 max-sm:grid-cols-[minmax(0,1fr)_auto] max-sm:px-4">
      <div><strong>{p.nombre}</strong><span className="block text-chico text-acero-2">{p.oficio}</span></div>
      <span className="text-chico text-acero-2 max-sm:row-start-2 max-sm:col-span-full">{p.ultimo_en ? `Último mensaje ${momento(p.ultimo_en)}` : 'Todavía no escribe'}</span>
      {valor === null ? (
        <div className="flex items-center gap-4">
          <strong className="tabular-nums">{p.m2_dia === null ? 'Sin definir' : p.m2_dia ? `${metros(p.m2_dia)} al día` : 'No instala'}</strong>
          <button type="button" className="min-h-[44px] font-semibold underline underline-offset-4" aria-label={`Cambiar los m² por día de ${p.nombre}`} onClick={() => poner(p.m2_dia === null ? '' : String(p.m2_dia).replace('.', ','))}>Cambiar</button>
        </div>
      ) : (
        <form className="flex items-center gap-2.5 max-sm:col-span-full" onSubmit={(e) => { e.preventDefault(); if (sirve) accion.mutate(esperar(obra, p, numero), { onSuccess: () => poner(null) }) }}>
          <input autoFocus aria-label={`m² por día de ${p.nombre}`} inputMode="decimal" maxLength={5} className="w-24!" value={valor} onChange={(e) => poner(e.target.value)} />
          <span>m² al día</span>
          <button className="boton boton-fuerte" disabled={!sirve || accion.isPending}>Guardar</button>
          <button type="button" className="min-h-[44px] underline underline-offset-4" onClick={() => poner(null)}>Cancelar</button>
        </form>
      )}
    </li>
  )
}
