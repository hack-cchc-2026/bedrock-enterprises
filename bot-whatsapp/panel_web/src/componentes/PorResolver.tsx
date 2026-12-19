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
    <li className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-2 border-l-8 bg-blanco px-[22px] py-5 max-sm:grid-cols-1" style={{ borderColor: ESTADO[t.tono].color }}>
      <h3><Icono n={ICONO[t.tipo]} /> {t.titulo}</h3>
      <p className="text-acero-2">{t.consecuencia}</p>
      <button type="button" disabled={accion.isPending} onClick={hacer}
        className={`boton sm:col-start-2 sm:row-span-2 sm:row-start-1 sm:min-w-[190px] ${fuerte ? 'boton-fuerte' : ''}`}>{t.boton}</button>
    </li>
  )
}

export function PorResolver({ tareas }: { tareas: T['Tarea'][] }) {
  const [todas, verTodas] = useState(false)
  const sobran = tareas.length - 4
  if (!tareas.length) return <p className="bg-blanco p-[22px]"><Icono n="check" /> Todo al día. Cuando algo necesite tu decisión, aparece aquí.</p>
  return (
    <div>
      <ul className="grid gap-2.5">{(todas ? tareas : tareas.slice(0, 4)).map((t, i) => <Fila key={t.id} t={t} fuerte={!i} />)}</ul>
      {sobran > 0 && <button type="button" className="boton mt-3.5" aria-expanded={todas} onClick={() => verTodas(!todas)}>{todas ? 'Ver menos' : `Ver ${sobran} más`}</button>}
    </div>
  )
}
