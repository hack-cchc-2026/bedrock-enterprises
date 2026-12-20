import { useState } from 'react'
import { esperar, useAccion, type T } from '../api'
import { metros, momento, pesos } from '../formato'
import { Dialogo } from './ui'

const decimal = (t: string) => Number(t.replace(',', '.'))
export const entero = (t: string) => Number(t.replace(/[$.\s]/g, ''))
const escrito = (n: number | null) => (n === null ? '' : String(n).replace('.', ','))

export function Cuadrilla({ o }: { o: T['Obra'] }) {
  const e = o.estimacion
  return (
    <section id="cuadrilla" className="panel mt-6 scroll-mt-4">
      <div className="px-6 pt-5 pb-4 max-sm:px-4"><h2>Cuadrilla</h2><p className="mt-1 text-acero-2">Cuánto esperas que instale cada uno por día y cuánto le pagas.</p></div>
      <ul className="divide-y divide-linea border-y border-linea">{o.cuadrilla.personas.map((p) => <Persona key={p.id} obra={o.codigo} p={p} />)}</ul>
      <p className="px-6 py-5 max-sm:px-4">{o.cuadrilla.m2_dia > 0
        ? <>Esperas <strong>{metros(o.cuadrilla.m2_dia)} por día</strong> entre todos.{e.m2_real !== null && <> Hasta hoy llevan {metros(e.m2_real)}. Catena estima con <strong>{metros(e.m2_usado)}</strong>, que junta las dos cosas y descuenta los días parados.</>}</>
        : 'Anota cuánto avanza cada maestro y Catena calcula cuándo terminan.'}</p>
    </section>
  )
}

function Persona({ obra, p }: { obra: string; p: T['Integrante'] }) {
  const accion = useAccion()
  const [abierto, abrir] = useState(false)
  const [m2, ponerM2] = useState('')
  const [costo, ponerCosto] = useState('')
  const [pago, ponerPago] = useState(p.pago)
  const sirve = m2.trim() !== '' && decimal(m2) >= 0 && decimal(m2) <= 100 && costo.trim() !== '' && entero(costo) >= 0
  const id = `p-${p.id}`
  return (
    <li className="grid grid-cols-[minmax(0,1.3fr)_minmax(0,1.1fr)_minmax(0,1.1fr)_auto] items-center gap-x-6 gap-y-1 px-6 py-3 max-sm:grid-cols-[minmax(0,1fr)_auto] max-sm:px-4">
      <div><strong>{p.nombre}</strong><span className="block text-chico text-acero-2">{p.oficio}</span></div>
      <span className="text-chico text-acero-2 max-sm:col-span-full max-sm:row-start-3">{p.ultimo_en ? `Último mensaje ${momento(p.ultimo_en)}` : 'Todavía no escribe'}</span>
      <div className="max-sm:col-span-full max-sm:row-start-2"><strong>{p.m2_dia === null ? 'Sin definir' : p.m2_dia ? `${metros(p.m2_dia)} al día` : 'No instala'}</strong>
        <span className="block text-chico text-acero-2">{p.costo === null ? 'Falta cuánto le pagas' : `${pesos(p.costo)} por ${p.pago === 'm2' ? 'm²' : 'día'}`}</span></div>
      <button type="button" className="min-h-[44px] font-semibold underline underline-offset-4 max-sm:row-start-1" aria-label={`Cambiar los datos de ${p.nombre}`}
        onClick={() => { ponerM2(escrito(p.m2_dia)); ponerCosto(escrito(p.costo)); ponerPago(p.pago); abrir(true) }}>Cambiar</button>
      <Dialogo abierto={abierto} alCambiar={abrir} titulo={p.nombre} detalle="La fecha de término y la ganancia se calculan de nuevo.">
        <form className="mt-5 grid gap-2.5" onSubmit={(ev) => { ev.preventDefault(); if (sirve) accion.mutate(esperar(obra, p, { m2_dia: decimal(m2), costo: entero(costo), pago }), { onSuccess: () => abrir(false) }) }}>
          <label htmlFor={id + 'm'}>m² que instala por día. Si no instala, escribe 0</label>
          <input id={id + 'm'} inputMode="decimal" maxLength={5} value={m2} onChange={(e) => ponerM2(e.target.value)} />
          <label htmlFor={id + 'g'} className="mt-2">Cómo le pagas</label>
          <select id={id + 'g'} value={pago} onChange={(e) => ponerPago(e.target.value as T['Integrante']['pago'])}><option value="dia">Por día</option><option value="m2">Por m² (a trato)</option></select>
          <label htmlFor={id + 'c'} className="mt-2">Cuánto te cuesta por {pago === 'm2' ? 'm²' : 'día, con cotizaciones'}</label>
          <input id={id + 'c'} inputMode="numeric" maxLength={11} value={costo} onChange={(e) => ponerCosto(e.target.value)} />
          <button className="boton boton-fuerte mt-3" disabled={!sirve || accion.isPending}>Guardar</button>
        </form>
      </Dialogo>
    </li>
  )
}
