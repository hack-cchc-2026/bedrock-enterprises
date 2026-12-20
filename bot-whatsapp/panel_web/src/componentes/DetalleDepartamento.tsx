import { useState } from 'react'
import { bloquear, corregir, pedirFoto, quitarRespaldo, revisar, subirFoto, useAccion, type T } from '../api'
import { ESTADO, palabra } from '../estados'
import { metros, momento, pesos, pila } from '../formato'
import { Etiqueta } from './Etiqueta'

// Sin foto también se puede revisar, pero queda escrito cómo
const OTRA_VIA = { acta: ['Tengo el acta', 'Número del acta'], 'libro de obra': ['Está en el libro de obra', 'Folio o fecha'], 'en terreno': ['Lo vi en terreno', 'Quién lo revisó'] } as const

function explicar(d: T['Departamento']) {
  switch (d.estado) {
    case 'pendiente': return 'Todavía no hay avances.'
    case 'ejecucion': return `Lleva ${d.pct}%. Faltan ${metros(d.m2 * (1 - d.pct / 100))}. Entra al cobro cuando esté terminado y con respaldo.`
    case 'respaldo': return <>Está terminado, pero falta revisar la foto o el acta. Con eso sumas <strong>{pesos(d.vale_neto)}</strong> a este cobro.</>
    case 'listo': return d.en_cobro ? 'Terminado y con respaldo. Ya va dentro de un cobro aprobado.' : <>Terminado y con respaldo. Aporta <strong>{pesos(d.vale_neto)}</strong> a este cobro.</>
    case 'reconocido': return 'Ya entró en un cobro anterior. Catena no deja cobrarlo dos veces.'
    case 'bloqueado': return `${d.motivo || 'Alguien avisó que no se puede trabajar aquí.'}${d.pct ? ` Quedó en ${d.pct}%.` : ''}`
  }
}

/** Se monta de nuevo al cambiar de departamento (key), así no quedan formularios a medias. */
export function DetalleDepartamento({ obra, maestro, d }: { obra: string; maestro: string; d: T['Departamento'] }) {
  const accion = useAccion()
  const [pct, ponerPct] = useState<number | null>(null)
  const [motivo, ponerMotivo] = useState('')
  const [revisando, revisarAhora] = useState(false)
  const [via, ponerVia] = useState<keyof typeof OTRA_VIA>('acta')
  const [referencia, ponerReferencia] = useState('')
  const E = ESTADO[d.estado]
  const abierto = !d.en_cobro && d.estado !== 'reconocido'
  const hacer = accion.mutate
  const nuevo = pct ?? d.pct

  return (
    <aside id="detalle" aria-label={`Departamento ${d.lote}`} className="scroll-mt-20 bg-blanco p-6 max-sm:p-5">
      <div className="mb-3 flex items-start justify-between gap-3">
        <h2><span className="block text-cuerpo font-normal tracking-normal text-tinta-2">Departamento</span>{d.lote}</h2>
        <Etiqueta tono={d.estado} icono={E.icono}>{palabra(d)}</Etiqueta>
      </div>
      <p>{explicar(d)}</p>
      {d.ultimo_mensaje && (
        <div className="dicho"><p>«{d.ultimo_mensaje.texto}»</p><p className="text-chico text-tinta-2">{d.ultimo_mensaje.quien}, {momento(d.ultimo_mensaje.creado_en)}</p></div>
      )}
      <p className="mt-2 text-tinta-2">{metros(d.m2)} de cerámica</p>
      {d.respaldo && <p className="mt-2 text-tinta-2">Respaldo: {d.respaldo.referencia}{d.respaldo.revisado_en && `, revisado ${momento(d.respaldo.revisado_en)}`}</p>}
      {d.evidencias.length > 0 && (
        <ul className="mt-3 grid grid-cols-3 gap-2">{d.evidencias.map((e) => (
          <li key={e.id}><a href={e.url} target="_blank" rel="noreferrer"><img src={e.url} alt={e.nota || `Foto del ${d.lote}`} className="aspect-square w-full object-cover" loading="lazy" /></a>
            <p className="text-chico text-tinta-2">{momento(e.creado_en)}</p></li>
        ))}</ul>
      )}

      {abierto && (
        <div className="mt-4 grid gap-2.5">
          {d.estado === 'respaldo' && (
            <>
              <button type="button" className="boton boton-fuerte" disabled={accion.isPending} onClick={() => hacer(pedirFoto(obra, d.lote))}>Pedir foto a {pila(maestro)}</button>
              {revisando
                ? <fieldset className="grid gap-2.5 border border-linea p-3.5"><legend className="px-1.5 font-semibold">¿Qué revisaste?</legend>
                    {d.evidencias.length > 0
                      ? <button type="button" className="boton" disabled={accion.isPending} onClick={() => { revisarAhora(false); hacer(revisar(obra, d.lote, 'foto')) }}>Vi la foto y está bien</button>
                      : <p className="text-tinta-2">No ha llegado ninguna foto. Si lo revisaste de otra forma, anota cómo.</p>}
                    <form className="grid gap-2.5 border-t border-linea pt-3" onSubmit={(e) => { e.preventDefault(); revisarAhora(false); hacer(revisar(obra, d.lote, via, referencia.trim())) }}>
                      <label htmlFor="via">{d.evidencias.length > 0 ? 'O lo revisaste de otra forma' : 'Cómo lo revisaste'}</label>
                      <select id="via" value={via} onChange={(e) => ponerVia(e.target.value as keyof typeof OTRA_VIA)}>{Object.entries(OTRA_VIA).map(([k, [nombre]]) => <option key={k} value={k}>{nombre}</option>)}</select>
                      <label htmlFor="referencia">{OTRA_VIA[via][1]}</label>
                      <input id="referencia" required maxLength={120} value={referencia} onChange={(e) => ponerReferencia(e.target.value)} />
                      <button className="boton" disabled={accion.isPending || !referencia.trim()}>Registrar la revisión</button>
                    </form>
                  </fieldset>
                : <button type="button" className="boton" onClick={() => revisarAhora(true)}>Ya lo revisé</button>}
            </>
          )}
          {d.estado === 'listo' && <button type="button" className="boton" disabled={accion.isPending} onClick={() => hacer(quitarRespaldo(obra, d))}>Quitar el respaldo</button>}
          {d.estado === 'bloqueado' && <button type="button" className="boton" disabled={accion.isPending} onClick={() => hacer(bloquear(obra, d, false))}>Ya se puede trabajar</button>}
          {d.pct > 0 && (
            <label className="boton focus-within:outline-3 focus-within:outline-offset-3 focus-within:outline-ejecucion">
              {accion.isPending && accion.variables.ruta.endsWith('/foto') ? 'Subiendo la foto…' : 'Subir una foto'}
              <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" disabled={accion.isPending}
                onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) hacer(subirFoto(obra, d.lote, f)) }} />
            </label>
          )}
          {d.estado !== 'listo' && (
            <details className="border-t border-linea">
              <summary className="flex min-h-[48px] items-center font-semibold underline">Corregir el avance</summary>
              <form onSubmit={(e) => { e.preventDefault(); ponerPct(null); hacer(corregir(obra, d, nuevo)) }}>
                <label htmlFor="pct">Cuánto está hecho: <strong className="cifra text-h2">{nuevo}%</strong></label>
                <input id="pct" type="range" min="0" max="100" step="5" value={nuevo} onChange={(e) => ponerPct(Number(e.target.value))} />
                <button className="boton w-full" disabled={accion.isPending || nuevo === d.pct}>Guardar {nuevo}%</button>
              </form>
            </details>
          )}
          {(d.estado === 'pendiente' || d.estado === 'ejecucion') && (
            <details className="border-t border-linea">
              <summary className="flex min-h-[48px] items-center font-semibold underline">No se puede trabajar</summary>
              <form className="grid gap-2.5" onSubmit={(e) => { e.preventDefault(); hacer(bloquear(obra, d, true, motivo.trim())) }}>
                <label htmlFor="motivo">¿Por qué?</label>
                <input id="motivo" required maxLength={200} value={motivo} onChange={(e) => ponerMotivo(e.target.value)} placeholder="La constructora no lo entrega" />
                <button className="boton" disabled={accion.isPending}>Marcar que no se puede trabajar</button>
              </form>
            </details>
          )}
        </div>
      )}
    </aside>
  )
}
