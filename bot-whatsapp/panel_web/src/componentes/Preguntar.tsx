import { useMutation } from '@tanstack/react-query'
import { MessageCircleQuestionMark } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { enviar, type T } from '../api'
import { TextoChat } from './TextoChat'
import { Dialogo } from './ui'

const SUGERIDAS = ['¿Cuánto puedo cobrar?', '¿Qué falta para el corte?', '¿Cómo van mis obras?', '¿Quién reportó hoy?', '¿Cuánto he gastado?']

export function Preguntar() {
  const [abierto, abrir] = useState(false)
  const [charla, sumar] = useState<{ mia: boolean; texto: string }[]>([])
  const [texto, escribir] = useState('')
  const fin = useRef<HTMLDivElement>(null)
  const decir = (mia: boolean, t: string) => sumar((c) => [...c, { mia, texto: t }])
  const pregunta = useMutation({
    mutationFn: (t: string) => enviar<T['Respuesta']>('/preguntar', { texto: t }),
    onMutate: (t) => { decir(true, t); escribir('') },
    onSuccess: (r) => decir(false, r.respuesta),
    onError: (e, t) => { decir(false, e.message); escribir(t) },
  })
  useEffect(() => { fin.current?.scrollIntoView({ block: 'nearest' }) }, [charla])

  return (
    <>
      <button type="button" onClick={() => abrir(true)}
        className="flex min-h-[48px] items-center gap-2 rounded-[6px] border-2 border-blanco bg-acero px-4 font-semibold text-blanco max-sm:fixed max-sm:right-4 max-sm:bottom-[86px] max-sm:z-7 max-sm:min-h-[52px] print:hidden">
        <MessageCircleQuestionMark aria-hidden="true" /> Preguntar
      </button>
      <Dialogo lado abierto={abierto} alCambiar={abrir} titulo="Pregúntale a BedRock" detalle="Responde lo mismo que por WhatsApp.">
        <div className="mt-4 flex-1 overflow-y-auto" aria-live="polite">
          {charla.map((m, i) => (
            <p key={i} className={`mb-3 w-fit max-w-[88%] px-3.5 py-3 ${m.mia ? 'ml-auto rounded-[10px_0_10px_10px] bg-listo-c' : 'rounded-[0_10px_10px_10px] bg-hormigon'}`}><TextoChat>{m.texto}</TextoChat></p>
          ))}
          {pregunta.isPending && <p className="text-acero-2">Buscando la respuesta…</p>}
          <div ref={fin} />
        </div>
        <div className={`my-3 flex gap-2 ${charla.length ? 'overflow-x-auto pb-2' : 'flex-col items-start'}`}>
          {SUGERIDAS.map((s) => <button key={s} type="button" disabled={pregunta.isPending} className="boton min-h-[48px] flex-none px-4 font-normal" onClick={() => pregunta.mutate(s)}>{s}</button>)}
        </div>
        <form className="flex gap-2" onSubmit={(e: FormEvent) => { e.preventDefault(); if (texto.trim() && !pregunta.isPending) pregunta.mutate(texto.trim()) }}>
          <input aria-label="Tu pregunta" placeholder="Escribe tu pregunta" maxLength={500} value={texto} onChange={(e) => escribir(e.target.value)} />
          <button className="boton boton-fuerte flex-none" disabled={pregunta.isPending}>Enviar</button>
        </form>
      </Dialogo>
    </>
  )
}
