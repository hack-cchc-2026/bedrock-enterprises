import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Edificio, Leyenda } from '../componentes/Edificio'
import { Etiqueta } from '../componentes/Etiqueta'
import { Avance } from '../componentes/FilaObra'
import { TextoChat } from '../componentes/TextoChat'
import { PLAZO } from '../estados'
import { hora, pct, pesos } from '../formato'

type Quien = 'luis' | 'juan'
const SUGERIDOS: Record<Quien, string[]> = {
  luis: ['Terminamos el 202 y dejamos el 204 a la mitad. Falta adhesivo', 'Terminamos el 204', 'Listo el 102', '¿Qué falta para el corte?'],
  juan: ['¿Cómo va Los Boldos?', '¿Cuánto puedo cobrar?', '¿Y el 204?', 'panel'],
}
const NOMBRE: Record<Quien, string> = { luis: 'Luis, maestro', juan: 'Juan, dueño' }

export function Demo() {
  const accion = useAccion()
  const obra = useRef<HTMLDivElement>(null)
  return (
    <>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div><h1>Demo</h1><p className="text-acero-2">Escribe como si fuera WhatsApp y mira cómo cambia la obra. Todo es ficticio.</p></div>
        <div className="flex flex-wrap gap-2.5">
          <button type="button" className="boton" disabled={accion.isPending} onClick={() => accion.mutate({ ruta: '/demo/cierre' })}>Pasar a las 18:00</button>
          <button type="button" className="boton" disabled={accion.isPending} onClick={() => accion.mutate({ ruta: '/demo/reiniciar' })}>Reiniciar demo</button>
        </div>
      </div>
      <div className="grid grid-cols-[400px_minmax(0,1fr)] items-start gap-7 max-md:grid-cols-1">
        <Con datos={useDatos<T['Chat']>('/demo/chat', 1000)}>{(c) => <Conversacion chat={c} />}</Con>
        <div ref={obra} className="scroll-mt-20">
          <Con datos={useDatos<T['Obra']>('/obras/boldos', 1000)}>{(o) => <EnVivo o={o} caja={obra} />}</Con>
        </div>
      </div>
    </>
  )
}

function Conversacion({ chat }: { chat: T['Chat'] }) {
  const [quien, ser] = useState<Quien>('luis')
  const [texto, escribir] = useState('')
  const accion = useAccion()
  const lista = useRef<HTMLDivElement>(null)
  const mensajes = chat[quien]
  const ultimo = mensajes.at(-1)
  useEffect(() => { lista.current?.scrollTo(0, lista.current.scrollHeight) }, [ultimo?.id, quien])

  function mandar(t: string) {
    escribir('')
    accion.mutate({
      ruta: '/demo/mensaje', cuerpo: { como: quien, texto: t },
      antes: (qc) => qc.setQueryData<T['Chat']>(['/demo/chat'], (c) => c && {
        ...c, [quien]: [...c[quien], { id: 'enviando', direccion: 'entrada', tipo: 'text', texto: t, foto: null, creado_en: new Date().toISOString() }],
      }),
    }, { onError: () => escribir(t) })
  }
  function adjuntar(f: File) {
    const q = new URLSearchParams({ como: quien, texto })
    escribir('')
    accion.mutate({ ruta: `/demo/adjunto?${q}`, cuerpo: f })
  }

  return (
    <section aria-label="Chat de prueba" className="bg-blanco">
      <div className="grid grid-cols-2 border-b-2 border-acero" role="group" aria-label="Quién escribe">
        {(['luis', 'juan'] as const).map((q) => <button key={q} type="button" aria-pressed={q === quien} onClick={() => ser(q)} className="min-h-[52px] px-3 font-semibold -outline-offset-3 aria-pressed:bg-acero aria-pressed:text-blanco">{NOMBRE[q]}</button>)}
      </div>
      {chat.lectura === 'reglas' && <p className="bg-respaldo-c px-4 py-2 text-chico">Claude no está conectado: se lee con reglas simples.</p>}
      <div ref={lista} aria-live="polite" tabIndex={0} role="log" aria-label="Mensajes" className="flex h-[380px] flex-col gap-2 overflow-y-auto bg-hormigon p-3.5 max-sm:h-[240px]">
        {!mensajes.length && <p className="m-auto text-center text-acero-2">Elige un mensaje de abajo o escribe el tuyo.</p>}
        {mensajes.map((m) => (
          <div key={m.id} className={`max-w-[88%] px-3 py-2 ${m.direccion === 'entrada' ? 'self-end rounded-[10px_0_10px_10px] bg-listo-c' : 'self-start rounded-[0_10px_10px_10px] bg-blanco'}`}>
            {m.foto && <img src={m.foto} alt="Foto enviada" className="mb-1 max-h-40" />}
            <TextoChat>{m.texto || (m.tipo === 'audio' ? 'Audio' : m.foto ? '' : 'Archivo')}</TextoChat>
            <span className="block text-right text-chico text-acero-2">{hora(m.creado_en)}</span>
          </div>
        ))}
      </div>
      <div className="flex gap-2 overflow-x-auto px-3.5 py-3 md:flex-wrap" role="group" aria-label="Mensajes sugeridos">
        {SUGERIDOS[quien].map((s) => <button key={s} type="button" disabled={accion.isPending} onClick={() => mandar(s)} className="min-h-[48px] flex-none rounded-[6px] border-2 border-losa px-3.5 py-1.5 text-left text-chico hover:bg-hormigon md:flex-initial">{s}</button>)}
      </div>
      <form className="flex flex-wrap gap-2 border-t border-linea p-3.5" onSubmit={(e) => { e.preventDefault(); if (texto.trim() && !accion.isPending) mandar(texto.trim()) }}>
        <input aria-label={`Escribir como ${NOMBRE[quien]}`} placeholder="Escribe un mensaje" maxLength={1000} value={texto} onChange={(e) => escribir(e.target.value)} />
        <label className="boton flex-1 px-3 focus-within:outline-3 focus-within:outline-offset-3 focus-within:outline-ejecucion">Foto o audio
          <input type="file" accept="image/jpeg,image/png,image/webp,audio/*,application/pdf" className="sr-only" disabled={accion.isPending}
            onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) adjuntar(f) }} /></label>
        <button className="boton boton-fuerte flex-1" disabled={accion.isPending}>Enviar</button>
      </form>
    </section>
  )
}

function EnVivo({ o, caja }: { o: T['Obra']; caja: React.RefObject<HTMLDivElement | null> }) {
  // En el celular la obra queda bajo el chat: cuando avanza, se muestra para ver caer las palmetas.
  const previo = useRef(o.avance_pct)
  useEffect(() => {
    if (o.avance_pct > previo.current && matchMedia('(width < 901px)').matches) caja.current?.scrollIntoView({ block: 'start' })
    previo.current = o.avance_pct
  }, [o.avance_pct, caja])
  return (
    <section aria-label={`${o.nombre} en vivo`}>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2>{o.nombre}</h2><Etiqueta tono={PLAZO[o.plazo].tono} icono={PLAZO[o.plazo].icono}>{PLAZO[o.plazo].nombre}</Etiqueta>
      </div>
      <div className="mb-3.5 grid grid-cols-3 gap-4 bg-acero p-4 text-blanco max-sm:gap-2 max-sm:p-3" aria-live="polite">
        <div><p className="text-chico">Avance</p><p className="cifra text-trabada max-sm:text-[24px]">{pct(o.avance_pct)}</p></div>
        <div><p className="text-chico">Puedes cobrar</p><p className="cifra text-trabada max-sm:text-[24px]">{pesos(o.cobro.neto)}</p></div>
        <div><p className="text-chico">Sin respaldo</p><p className="cifra text-trabada text-respaldo max-sm:text-[24px]">{pesos(o.cobro.trabado)}</p></div>
      </div>
      <Avance hecho={o.avance_pct} debe={o.esperado_pct} />
      <div className="mt-4"><Edificio deptos={o.departamentos} /></div>
      <Leyenda />
      <Link to="/obras/boldos" className="boton mt-4">Abrir la obra</Link>
    </section>
  )
}
