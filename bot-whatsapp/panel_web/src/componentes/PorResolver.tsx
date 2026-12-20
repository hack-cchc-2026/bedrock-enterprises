import { useState } from 'react'
import { useNavigate } from 'react-router'
import { pedirFoto, resolver, useAccion, type T } from '../api'
import { ESTADO } from '../estados'
import { Icono, type NombreIcono } from './Icono'

const ICONO: Record<T['Tarea']['tipo'], NombreIcono> = {
  respaldo: 'camara', cobro: 'plata', atraso: 'reloj', problema: 'caja', bloqueo: 'alto', gasto: 'boleta',
}

function Fila({ t, fuerte }: { t: T['Tarea']; fuerte: boolean }) {
  const ir = useNavigate()
  const accion = useAccion()
  const { tipo, ruta, obra, lote, problema } = t.accion
  function hacer() {
    if (tipo === 'ir' && ruta) return ir(ruta)
    if (tipo === 'pedir_foto' && obra && lote) accion.mutate(pedirFoto(obra, lote))
    if (tipo === 'resolver' && problema != null) accion.mutate(resolver(problema, obra))
  }
  return (
    <li className="grid grid-cols-[44px_minmax(0,1fr)_auto] items-center gap-x-4 gap-y-3 max-lg:grid-cols-[44px_minmax(0,1fr)] px-6 py-4 max-sm:grid-cols-[44px_minmax(0,1fr)] max-sm:px-4">
      <span className="grid size-11 place-items-center rounded-control" style={{ background: ESTADO[t.tono].claro }}><Icono n={ICONO[t.tipo]} className="size-[22px]" /></span>
      <div>
        <h3 className="leading-snug">{t.titulo}</h3>
        <p className="leading-snug text-tinta-2">{t.consecuencia}</p>
      </div>
      <button type="button" disabled={accion.isPending} onClick={hacer} className={`boton max-lg:col-start-2 max-lg:justify-self-start max-sm:col-span-full max-sm:justify-self-stretch ${fuerte ? 'boton-fuerte' : ''}`}>{t.boton}</button>
    </li>
  )
}

export function PorResolver({ tareas }: { tareas: T['Tarea'][] }) {
  const [todas, verTodas] = useState(false)
  const sobran = tareas.length - 3
  return (
    <section className="panel">
      <div className="flex min-h-[68px] items-center justify-between gap-3 px-6 max-sm:px-4">
        <h2>Por resolver</h2>
        {sobran > 0 && <button type="button" className="min-h-[44px] font-semibold underline underline-offset-4" aria-expanded={todas} onClick={() => verTodas(!todas)}>{todas ? 'Ver menos' : `Ver las ${tareas.length}`}</button>}
      </div>
      {tareas.length
        ? <ul className="divide-y divide-linea border-t border-linea">{(todas ? tareas : tareas.slice(0, 3)).map((t, i) => <Fila key={t.id} t={t} fuerte={!i} />)}</ul>
        : <p className="border-t border-linea px-6 py-6 max-sm:px-4"><Icono n="check" /> Todo al día</p>}
    </section>
  )
}
