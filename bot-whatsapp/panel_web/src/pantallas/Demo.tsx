import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Edificio } from '../componentes/Edificio'
import { Etiqueta } from '../componentes/Etiqueta'
import { Avance } from '../componentes/FilaObra'
import { Icono, Marca, type NombreIcono } from '../componentes/Icono'
import { TextoChat } from '../componentes/TextoChat'
import { PLAZO } from '../estados'
import { hora, pct, pesos } from '../formato'

type Quien = T['PasoDia']['chat']
const SUGERIDOS: Record<Quien, string[]> = {
  luis: ['Terminamos el 202 y dejamos el 204 a la mitad. Falta adhesivo', 'Listo el 102', '¿Qué falta para el corte?'],
  juan: ['¿Cuánto puedo cobrar?', '¿Cómo va Los Boldos?', '¿Y el 204?'],
  equipo: [],
}
const NOMBRE: Record<Quien, string> = { luis: 'Luis, maestro', juan: 'Juan, dueño', equipo: 'Equipo' }
const VIA: Record<T['PasoDia']['via'], NombreIcono> = { texto: 'pregunta', audio: 'audio', foto: 'camara', boleta: 'boleta', panel: 'check', cierre: 'reloj' }

/** Pensada para proyectar: todo cabe en 1280 × 720 sin bajar la página. */
export function Demo() {
  return <Con datos={useDatos<T['Dia']>('/demo/dia', 2000)}>{(d) => <Escena dia={d} />}</Con>
}

function Escena({ dia: { hecho, siguiente, total } }: { dia: T['Dia'] }) {
  const accion = useAccion()
  const [obra, verObra] = useState(hecho?.obra ?? 'boldos')
  const [quien, ser] = useState<Quien>(hecho?.chat ?? 'luis')
  const n = hecho?.n ?? 0
  const [visto, ver] = useState(n)
  if (visto !== n) { ver(n); verObra(hecho?.obra ?? 'boldos'); ser(hecho?.chat ?? 'luis') }
  const avanzando = accion.isPending && accion.variables.ruta === '/demo/dia'

  return (
    <div className="flex flex-col md:h-dvh">
      <header className="flex flex-wrap items-center gap-x-5 gap-y-2 border-b border-linea bg-blanco px-5 py-2">
        <Link to="/" aria-label="Catena, volver al panel"><Marca /></Link>
        <p className="text-acero-2 max-md:hidden">Un día de obra. Datos ficticios.</p>
        <div className="ml-auto flex flex-wrap gap-2">
          <Link to="/" className="boton min-h-[44px]">Ver el panel</Link>
          <button type="button" className="boton min-h-[44px]" disabled={accion.isPending} onClick={() => accion.mutate({ ruta: '/demo/reiniciar' })}>Reiniciar</button>
        </div>
      </header>

      <section aria-label="Guion del día" aria-live="polite" className="flex items-center gap-5 border-b border-linea bg-blanco px-5 py-2.5 max-md:flex-col max-md:items-stretch max-md:gap-3">
        {hecho ? (
          <>
            <p className="cifra text-[28px] max-md:hidden">{hecho.hora}</p>
            <div className="min-w-0 flex-1 leading-snug">
              <p className="line-clamp-2"><span className="md:hidden">{hecho.hora} </span><strong><Icono n={VIA[hecho.via]} /> {hecho.quien}:</strong> {hecho.texto}</p>
              <p className="text-acero-2">{hecho.idea}</p>
            </div>
          </>
        ) : <p className="flex-1 leading-snug"><strong>Son las 8 de la mañana y la obra está por partir.</strong> <span className="text-acero-2">Avanza paso a paso, o escribe tú en el chat.</span></p>}
        {siguiente
          ? <button type="button" className="boton boton-fuerte flex-none" disabled={accion.isPending} onClick={() => accion.mutate({ ruta: '/demo/dia', callado: true })}>{avanzando ? 'Catena está leyendo…' : n ? `Siguiente paso, ${siguiente.n} de ${total}` : 'Empezar el día'}</button>
          : <Link to="/cobros" className="boton boton-fuerte flex-none">Fin del día. Ver los cobros</Link>}
      </section>

      <div className="grid min-h-0 flex-1 grid-cols-[384px_minmax(0,1fr)] max-md:grid-cols-1">
        <Con datos={useDatos<T['Chat']>('/demo/chat', 1000)}>{(c) => <Conversacion chat={c} quien={quien} ser={ser} />}</Con>
        <div className="flex min-h-0 flex-col bg-acero px-6 py-4 text-blanco max-sm:px-4">
          <Con key={obra} datos={useDatos<T['Obra']>(`/obras/${obra}`, 1000)}>{(o) => <EnVivo o={o} />}</Con>
        </div>
      </div>
    </div>
  )
}

function Conversacion({ chat, quien, ser }: { chat: T['Chat']; quien: Quien; ser: (q: Quien) => void }) {
  const [texto, escribir] = useState('')
  const accion = useAccion()
  const lista = useRef<HTMLDivElement>(null)
  const mensajes = chat[quien]
  const ultimo = mensajes.at(-1)
  useEffect(() => { lista.current?.scrollTo(0, lista.current.scrollHeight) }, [ultimo?.id, quien])

  function mandar(t: string) {
    if (quien === 'equipo') return
    escribir('')
    accion.mutate({
      ruta: '/demo/mensaje', cuerpo: { como: quien, texto: t }, callado: true,
      antes: (qc) => qc.setQueryData<T['Chat']>(['/demo/chat'], (c) => c && {
        ...c, [quien]: [...c[quien], { id: 'enviando', direccion: 'entrada', tipo: 'text', texto: t, foto: null, quien: null, creado_en: new Date().toISOString() }],
      }),
    }, { onError: () => escribir(t) })
  }
  function adjuntar(f: File) {
    const q = new URLSearchParams({ como: quien, texto })
    escribir('')
    accion.mutate({ ruta: `/demo/adjunto?${q}`, cuerpo: f, callado: true })
  }

  return (
    <section aria-label="Chat de prueba" className="flex min-h-0 flex-col border-r border-linea bg-hormigon">
      <div className="grid grid-cols-[1.2fr_1.1fr_.8fr] border-b border-linea bg-blanco" role="group" aria-label="De quién es el chat">
        {(['luis', 'juan', 'equipo'] as const).map((q) => <button key={q} type="button" aria-pressed={q === quien} onClick={() => ser(q)} className="min-h-[46px] border-b-3 border-transparent px-2 text-acero-2 -outline-offset-3 aria-pressed:border-acero aria-pressed:font-semibold aria-pressed:text-acero">{NOMBRE[q]}</button>)}
      </div>
      <div ref={lista} aria-live="polite" tabIndex={0} role="log" aria-label="Mensajes" className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-3.5 max-md:h-[320px] max-md:flex-none">
        {!mensajes.length && <p className="m-auto text-center text-acero-2">{quien === 'equipo' ? 'Aquí aparecen los mensajes de los demás.' : 'Todavía no hay mensajes hoy.'}</p>}
        {mensajes.map((m) => (
          <div key={m.id} className={`max-w-[90%] px-3 py-2 leading-snug ${m.direccion === 'entrada' ? 'self-end rounded-[8px_0_8px_8px] bg-ejecucion-c' : 'self-start rounded-[0_8px_8px_8px] bg-blanco'}`}>
            {m.quien && <p className="text-chico font-semibold">{m.direccion === 'entrada' ? m.quien : `Catena a ${m.quien}`}</p>}
            {m.foto && <img src={m.foto} alt="Foto enviada" className="mb-1 h-36 w-auto" />}
            {m.tipo === 'audio' && <Icono n="audio" />} <TextoChat>{m.texto || (m.tipo === 'audio' ? 'Audio' : m.foto ? '' : 'Archivo')}</TextoChat>
            <span className="block text-right text-chico leading-tight text-acero-2">{hora(m.creado_en)}</span>
          </div>
        ))}
      </div>
      {quien !== 'equipo' && (
        <div className="border-t border-linea bg-blanco p-3">
          <div className="mb-2.5 flex gap-2 overflow-x-auto" role="group" aria-label="Mensajes sugeridos">
            {SUGERIDOS[quien].map((s) => <button key={s} type="button" disabled={accion.isPending} onClick={() => mandar(s)} title={s} className="min-h-[44px] max-w-[230px] flex-none truncate rounded-[4px] border border-losa px-3 text-chico hover:border-acero">{s}</button>)}
          </div>
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (texto.trim() && !accion.isPending) mandar(texto.trim()) }}>
            <label className="boton flex-none px-3 focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-ejecucion"><Icono n="camara" className="size-6" /><span className="sr-only">Mandar foto o audio</span>
              <input type="file" accept="image/jpeg,image/png,image/webp,audio/*,application/pdf" className="sr-only" disabled={accion.isPending}
                onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) adjuntar(f) }} /></label>
            <input aria-label={`Escribir como ${NOMBRE[quien]}`} placeholder="Escribe un mensaje" maxLength={1000} value={texto} onChange={(e) => escribir(e.target.value)} />
            <button className="boton flex-none" disabled={accion.isPending}>Enviar</button>
          </form>
        </div>
      )}
    </section>
  )
}

function EnVivo({ o }: { o: T['Obra'] }) {
  const cifras = [
    { n: 'Avance', v: pct(o.avance_pct), c: '' },
    { n: o.cobro.id ? 'Cobro presentado' : 'Listo para cobrar', v: pesos(o.cobro.neto), c: '' },
    { n: 'Sin respaldo', v: pesos(o.cobro.trabado), c: o.cobro.trabado ? 'text-respaldo' : 'text-niebla' },
  ]
  return (
    <section aria-label={`${o.nombre} en vivo`} className="flex min-h-0 flex-1 flex-col">
      <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-2" aria-live="polite">
        <div className="flex flex-wrap items-center gap-3"><h2 className="text-[26px]">{o.nombre}</h2><span className="text-acero"><Etiqueta tono={PLAZO[o.plazo].tono} icono={PLAZO[o.plazo].icono}>{PLAZO[o.plazo].nombre}</Etiqueta></span></div>
        <dl className="flex gap-8 max-sm:w-full max-sm:justify-between max-sm:gap-3">{cifras.map((x) => <div key={x.n}><dt className="text-chico leading-tight text-niebla">{x.n}</dt><dd className={`cifra text-[26px] max-sm:text-[21px] ${x.c}`}>{x.v}</dd></div>)}</dl>
      </div>
      <Avance hecho={o.avance_pct} debe={o.esperado_pct} noche />
      <div className="flex min-h-0 flex-1 items-center pt-2"><Edificio deptos={o.departamentos} className="h-full max-h-full max-md:h-auto" /></div>
    </section>
  )
}
