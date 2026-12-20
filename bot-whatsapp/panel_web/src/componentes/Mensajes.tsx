import { useState } from 'react'
import { Link } from 'react-router'
import { momento } from '../formato'
import { Icono } from './Icono'

interface Fila { id: string; quien: string; texto: string; creado_en: string; resultado: string; frenado: boolean; codigo?: string; obra?: string }

/** Lo que llegó por WhatsApp y qué hizo Katena con cada mensaje. */
export function Mensajes({ filas, primeros = 5 }: { filas: Fila[]; primeros?: number }) {
  const [todos, ver] = useState(false)
  if (!filas.length) return <p className="border-t border-linea px-6 py-6 text-tinta-2 max-sm:px-4">Todavía no llegan mensajes. Cuando un maestro escriba por WhatsApp, aparece aquí.</p>
  return (
    <>
      <ul className="divide-y divide-linea border-t border-linea">{(todos ? filas : filas.slice(0, primeros)).map((a) => (
        <li key={a.id} className="px-6 py-4 max-sm:px-4">
          <p className="flex flex-wrap justify-between gap-x-3 leading-snug"><span><strong>{a.quien}</strong>{a.obra && <> en <Link to={`/obras/${a.codigo}`} className="underline underline-offset-4">{a.obra}</Link></>}</span><span className="text-chico text-tinta-2">{momento(a.creado_en)}</span></p>
          <p className="mt-1 wrap-anywhere">«{a.texto}»</p>
          <p className={`mt-1.5 text-chico leading-snug ${a.frenado ? 'w-fit rounded-control bg-respaldo-c px-2 py-1 font-semibold' : 'text-tinta-2'}`}>{a.frenado && <><Icono n="alto" /> </>}{a.resultado}</p>
        </li>
      ))}</ul>
      {filas.length > primeros && <button type="button" className="min-h-[52px] w-full border-t border-linea font-semibold hover:bg-porcelana" aria-expanded={todos} onClick={() => ver(!todos)}>{todos ? 'Ver menos' : 'Ver más mensajes'}</button>}
    </>
  )
}
