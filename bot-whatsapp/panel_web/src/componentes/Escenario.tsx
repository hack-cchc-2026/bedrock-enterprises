import { useEffect, useRef, type ReactNode } from 'react'
import { useNavigate } from 'react-router'
import { hora, plural } from '../formato'
import { Cifras, dias } from './Cifras'
import { Edificio } from './Edificio'
import { Icono } from './Icono'
import { Proceso, TONO } from './Proceso'
import type { Reproductor } from './reproductor'
import type { T } from '../api'

/** La obra en vivo. Cuando llega un mensaje, la cámara va al departamento del que habla. */
export function Escenario({ vivo, r, puede, className, children }: { vivo: T['Vivo']; r: Reproductor; puede: boolean; className: string; children?: ReactNode }) {
  const ir = useNavigate()
  const { obra, suceso: s, cerca, pasos, cifras } = r
  if (!obra || !cifras) return null
  const tarde = cifras.termino ? dias(obra.contrato, cifras.termino) : 0
  const foco = cerca && s && pasos.length ? s.lotes : []
  const otros = vivo.sucesos.filter((x) => x.id !== s?.id && x.tono).slice(0, 3)
  return (
    <section aria-label="La obra en vivo" className={`grid grid-cols-[minmax(0,1fr)_380px] max-md:grid-cols-1 ${className}`}>
      <div className="flex min-h-0 min-w-0 flex-col overflow-hidden bg-noche px-7 pt-5 pb-3 max-lg:px-6 text-blanco max-sm:px-4">
        <div className="z-1 flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
          <div>
            <h1 className="text-[24px]! max-sm:text-[22px]!">{obra.nombre}</h1>
            {cifras.termino && <p className="mt-1 flex items-center gap-2 text-chico text-noche-4"><Icono n={tarde > 0 ? 'reloj' : 'check'} /> {tarde === 0 ? 'Terminan en la fecha del contrato' : `Terminan ${plural(Math.abs(tarde), 'día', 'días')} ${tarde > 0 ? 'después' : 'antes'} del contrato`}</p>}
          </div>
          <div className="flex gap-1 rounded-control bg-noche-2 p-1" role="group" aria-label="Obra">
            {vivo.obras.map((o) => <button key={o.codigo} type="button" aria-pressed={o.codigo === obra.codigo} onClick={() => r.verObra(o.codigo)} className="min-h-9 rounded-[7px] px-2.5 text-chico font-semibold text-noche-4 transition-colors hover:text-blanco aria-pressed:bg-blanco aria-pressed:text-noche max-sm:px-2.5">{o.corto}</button>)}
          </div>
        </div>
        <div className="-mx-7 mt-3 flex min-h-0 flex-1 items-center overflow-hidden px-7 pb-3 max-sm:-mx-4 max-sm:px-4 max-md:py-4"><Edificio key={obra.codigo} deptos={r.deptos} foco={foco} quien={cerca ? s?.quien : undefined} alElegir={(l) => ir(`/obras/${obra.codigo}?depto=${l}`)} className="h-full max-h-full max-md:h-auto" /></div>
        <div className="z-1 -mx-7 border-t border-noche-2 bg-noche px-7 pt-3 max-sm:-mx-4 max-sm:px-4"><Cifras c={cifras} antes={s && r.cambio ? s.antes : null} /></div>
      </div>
      <div className="flex min-h-0 flex-col border-l border-linea bg-blanco">
        <Seguir clave={`${s?.id}${pasos.length}${r.listo}`}><Proceso r={r} puede={puede} /></Seguir>
        {(otros.length > 0 || s) && (
          <ul className="border-t border-linea p-2 text-chico">
            {s && r.listo && <Fila s={s} texto="Verlo de nuevo" alVer={r.repetir} />}
            {otros.map((x) => <Fila key={x.id} s={x} texto={x.titulo} alVer={r.repetir} />)}
          </ul>
        )}
        {children}
      </div>
    </section>
  )
}

/** Baja solo cuando aparece un paso nuevo, para que siempre se vea lo último. */
function Seguir({ clave, children }: { clave: string; children: ReactNode }) {
  const caja = useRef<HTMLDivElement>(null)
  useEffect(() => { caja.current?.scrollTo({ top: caja.current.scrollHeight, behavior: 'smooth' }) }, [clave])
  return <div ref={caja} tabIndex={0} className="flex min-h-0 flex-1 flex-col overflow-y-auto p-5 -outline-offset-3">{children}</div>
}

function Fila({ s, texto, alVer }: { s: T['Suceso']; texto: string; alVer: (id: string) => void }) {
  const t = TONO[s.tono ?? 'duda']
  return (
    <li><button type="button" onClick={() => alVer(s.id)} className="flex min-h-9 w-full items-center gap-2.5 rounded-control px-3 text-left hover:bg-porcelana">
      <Icono n={t.icono} className={`size-4 ${t.color}`} /><span className="truncate">{texto}</span><span className="ml-auto flex-none text-tinta-2 tabular-nums">{s.corto} {hora(s.creado_en)}</span>
    </button></li>
  )
}
