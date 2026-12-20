import { useState } from 'react'
import { Link } from 'react-router'
import { useDatos, type T } from '../api'
import { Icono } from './Icono'
import { TONO } from './Proceso'

/** En las otras páginas: algo acaba de pasar en una obra, con el camino para verlo. */
export function AvisoVivo() {
  const { data } = useDatos<T['Vivo']>('/vivo', 3000)
  const s = data?.sucesos[0]
  const [visto, ver] = useState<string | null>(null)
  if (data && visto === null) ver(s?.id ?? '')
  if (!s?.tono || visto === null || s.id === visto) return null
  const t = TONO[s.tono]
  return (
    <div role="status" className="entra fixed right-5 bottom-5 z-8 flex w-[min(92vw,420px)] items-center gap-3 rounded-tarjeta border border-linea bg-blanco p-3 pl-4 shadow-[0_12px_32px_rgb(18_26_46/.16)] max-sm:right-[4vw] max-sm:bottom-20 print:hidden">
      <Icono n={t.icono} className={`size-5 ${t.color}`} />
      <p className="min-w-0 flex-1 leading-snug"><strong>{s.titulo}</strong><span className="block text-chico text-tinta-2">{s.quien.split(' ')[0]} en {s.corto}</span></p>
      <Link to="/" onClick={() => ver(s.id)} className="boton">Ver</Link>
      <button type="button" aria-label="Cerrar" onClick={() => ver(s.id)} className="grid size-9 place-items-center rounded-control text-tinta-2 hover:bg-porcelana"><Icono n="cerrar" /></button>
    </div>
  )
}
