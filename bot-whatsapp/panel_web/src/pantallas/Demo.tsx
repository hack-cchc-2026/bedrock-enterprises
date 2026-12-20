import { useEffect, useRef, useState } from 'react'
import { useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Escenario } from '../componentes/Escenario'
import { Icono } from '../componentes/Icono'
import { useReproductor, type Reproductor } from '../componentes/reproductor'
import { TextoChat } from '../componentes/TextoChat'
import { hora } from '../formato'

type Quien = 'luis' | 'juan'
const NOMBRE: Record<Quien, string> = { luis: 'Maestro', juan: 'Jefe' }

/** Para presentar: el WhatsApp a la izquierda y la obra reaccionando al lado. Cabe en 1280 × 720. */
export function Demo() {
  return <Con datos={useDatos<T['Vivo']>('/vivo', 800)}>{(v) => <Escena vivo={v} />}</Con>
}

function Escena({ vivo }: { vivo: T['Vivo'] }) {
  const r = useReproductor(vivo)
  return (
    <Escenario vivo={vivo} r={r} puede className="md:h-[calc(100dvh-60px)]">
      <div className="flex min-h-0 flex-col gap-4 border-r border-linea bg-blanco p-4">
        <Con datos={useDatos<T['Chat']>('/demo/chat', 1000)}>{(c) => <Telefono chat={c} r={r} />}</Con>
        <Controles />
      </div>
    </Escenario>
  )
}

/** Solo muestra. Primero el maestro que escribe; cuando Catena avisa, el jefe que recibe. */
function Telefono({ chat, r }: { chat: T['Chat']; r: Reproductor }) {
  const [quien, ser] = useState<Quien>('luis')
  const llego = r.pasos.some((p) => p.clave === 'aviso')
  const [antes, marcar] = useState({ id: r.suceso?.id, llego })
  if (antes.id !== r.suceso?.id || antes.llego !== llego) {
    marcar({ id: r.suceso?.id, llego })
    ser(llego ? 'juan' : 'luis')
  }
  // El aviso ya está en el servidor, pero en pantalla aparece cuando el proceso llega a ese paso
  const corte = !r.listo && r.suceso && !llego ? r.suceso.creado_en : null
  const mensajes = chat[quien].filter((m) => !corte || quien === 'luis' || m.creado_en < corte)
  const lista = useRef<HTMLDivElement>(null)
  const ultimo = mensajes.at(-1)
  useEffect(() => { lista.current?.scrollTo(0, lista.current.scrollHeight) }, [ultimo?.id, quien])
  return (
    <section aria-label="WhatsApp" className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-[26px] border-[6px] border-tinta bg-[#eef1f0] max-md:h-[440px] max-md:flex-none">
      <div className="flex gap-1 bg-tinta px-3 pt-0.5 pb-1.5" role="group" aria-label="De quién es el teléfono">
        {(['luis', 'juan'] as const).map((q) => <button key={q} type="button" aria-pressed={q === quien} onClick={() => ser(q)} className="min-h-9 flex-1 rounded-control text-[13px] text-noche-4 transition-colors aria-pressed:bg-[#2b3550] aria-pressed:font-semibold aria-pressed:text-blanco">{NOMBRE[q]}</button>)}
      </div>
      <div ref={lista} tabIndex={0} role="log" aria-label="Mensajes" className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-3 text-[15px]">
        {!mensajes.length && <p className="m-auto text-center text-tinta-2">Todavía no hay mensajes hoy</p>}
        {mensajes.map((m) => (
          <div key={m.id} className={`entra max-w-[92%] flex-none px-3 py-2 leading-snug wrap-anywhere ${m.direccion === 'entrada' ? 'self-end rounded-[12px_4px_12px_12px] bg-[#d5f2cf]' : 'self-start rounded-[4px_12px_12px_12px] bg-blanco'}`}>
            {m.foto && <img src={m.foto} alt="Foto enviada" className="mb-1 h-28 w-auto rounded-control" />}
            {m.tipo === 'audio' && <Icono n="audio" />} <TextoChat>{m.texto || (m.tipo === 'audio' ? 'Audio' : m.foto ? '' : 'Archivo')}</TextoChat>
            <span className="block text-right text-[12px] leading-tight text-tinta-2">{hora(m.creado_en)}</span>
          </div>
        ))}
      </div>
    </section>
  )
}

function Controles() {
  const accion = useAccion()
  const dia = useDatos<T['Dia']>('/demo/dia', 3000)
  const hacer = (ruta: string) => accion.mutate({ ruta, callado: true })
  const siguiente = dia.data?.siguiente
  return (
    <div className="grid grid-cols-2 gap-2">
      <button type="button" className="boton px-2" disabled={accion.isPending} onClick={() => hacer('/demo/noticia/buena')}><Icono n="check" className="size-5 text-listo" />Buena</button>
      <button type="button" className="boton px-2" disabled={accion.isPending} onClick={() => hacer('/demo/noticia/mala')}><Icono n="alto" className="size-5 text-bloqueado" />Mala</button>
      <button type="button" className="boton px-2" disabled={accion.isPending} onClick={() => hacer('/demo/noticia/dudosa')}><Icono n="pregunta" className="size-5 text-tinta-2" />Dudosa</button>
      <button type="button" className="boton px-2" disabled={accion.isPending} onClick={() => hacer('/demo/reiniciar')}>Reiniciar</button>
      {siguiente && <button type="button" className="col-span-2 min-h-9 text-chico font-semibold text-tinta-2 hover:text-tinta" disabled={accion.isPending} onClick={() => hacer('/demo/dia')}>Día completo, paso {siguiente.n} de {dia.data!.total}</button>}
    </div>
  )
}
