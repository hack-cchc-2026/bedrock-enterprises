import type { ReactNode } from 'react'
import { Link, useParams } from 'react-router'
import { Toaster } from 'sonner'
import { enAviso, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { gana } from '../componentes/Conviene'
import { NIVEL } from '../componentes/Estimacion'
import { Icono, Marca } from '../componentes/Icono'
import { fechaCorta, momento, pesos } from '../formato'

/** Se abre desde el enlace de WhatsApp, casi siempre en el teléfono. Muestra un solo aviso, sin menú ni sesión. */
export function Aviso() {
  const { llave = '' } = useParams()
  return (
    <div className="min-h-dvh">
      <header className="flex min-h-[60px] items-center border-b border-linea bg-blanco px-5"><Marca /></header>
      <main className="mx-auto max-w-[680px] px-5 py-6 max-sm:px-4">
        <Con datos={useDatos<T['AvisoDetalle']>(`/avisos/${llave}`, 5000)}>{(a) => <Vista a={a} llave={llave} />}</Con>
      </main>
      <Toaster position="bottom-center" />
    </div>
  )
}

const Parte = ({ titulo, children }: { titulo: string; children: ReactNode }) => <section className="mt-7"><h2>{titulo}</h2>{children}</section>

function Vista({ a, llave }: { a: T['AvisoDetalle']; llave: string }) {
  const accion = useAccion()
  const n = NIVEL[a.nivel]
  const c = a.conviene
  return (
    <>
      <p className="text-tinta-2">{a.obra}, {momento(a.creado_en)}</p>
      <h1 className={`mt-2 flex items-start gap-3 rounded-tarjeta px-4 py-4 text-[26px] ${n.fondo}`}><Icono n={n.icono} className="mt-1 size-7" />{a.titulo}</h1>
      {a.anulado && <p className="mt-4 rounded-control border border-linea bg-blanco px-4 py-3"><strong>Este aviso se anuló.</strong> Ya no cuenta en la obra.</p>}

      <Parte titulo="El problema">
        <ul className="mt-2 grid gap-1">{a.que.map((q) => <li key={q}><strong>{q}</strong></li>)}</ul>
        {a.original && <blockquote className="dicho mb-0 bg-blanco!">«{a.original}»<span className="block text-chico text-tinta-2">{a.quien}</span></blockquote>}
      </Parte>

      <Parte titulo="Qué significa"><p className="mt-2">{a.significa}</p></Parte>

      {a.numeros.length > 0 && <Parte titulo="Los números">
        <dl className="panel mt-3 divide-y divide-linea">{a.numeros.map((x) => (
          <div key={x.nombre} className="px-4 py-3.5">
            <dt className="text-tinta-2">{x.nombre}</dt>
            <dd className="mt-0.5 flex flex-wrap items-baseline gap-x-3"><strong className="cifra text-h2">{x.ahora}</strong>
              <span className="text-tinta-2">{x.antes === x.ahora ? 'igual que antes' : `antes ${x.antes}`}</span></dd>
            <dd className="mt-0.5 text-chico text-tinta-2">{x.nota}</dd>
          </div>
        ))}</dl>
      </Parte>}

      {c && <section className="panel mt-7 px-5 py-5">
        <h2 className="flex items-center gap-2.5"><Icono n="idea" className="size-6" />Lo que más te conviene</h2>
        <p className="mt-3 text-h3 font-semibold">{c.que}</p>
        <p className="mt-1.5 text-tinta-2">{c.por}</p>
        <ul className="mt-3 grid gap-1">{c.obras.filter((o) => o.antes !== o.despues || o.termino_antes !== o.termino_despues).map((o) => (
          <li key={o.obra}>{o.obra}: hoy {gana(o.antes)}, con el cambio <strong>{gana(o.despues)}</strong>{o.termino_antes !== o.termino_despues && <> y termina el <strong>{fechaCorta(o.termino_despues)}</strong></>}</li>
        ))}</ul>
        <p className="mt-3">En total ganas <strong className="text-listo">{pesos(c.mejora)} más</strong>.</p>
        {a.aplicado ? <p className="mt-4 flex items-center gap-2 font-semibold text-listo"><Icono n="check" /> Ya hiciste este cambio</p>
          : a.se_aplica && <button type="button" className="boton boton-fuerte mt-4 w-full" disabled={accion.isPending} onClick={() => accion.mutate(enAviso(llave, 'aplicar'))}>Hacer ese cambio</button>}
      </section>}

      {a.hacer.length > 0 && <Parte titulo={c ? 'También puedes' : 'Qué puedes hacer'}>
        <ul className="mt-2 grid list-disc gap-2 pl-5">{a.hacer.map((h) => <li key={h}>{h}</li>)}</ul>
      </Parte>}

      <div className="mt-8 grid gap-2.5 border-t border-linea pt-5">
        <Link to={`/obras/${a.codigo}`} className="boton">Ver la obra completa</Link>
        {a.se_anula && <button type="button" className="min-h-[48px] underline underline-offset-4" disabled={accion.isPending} onClick={() => accion.mutate(enAviso(llave, 'anular'))}>Esto no es así, anular el aviso</button>}
      </div>
    </>
  )
}
