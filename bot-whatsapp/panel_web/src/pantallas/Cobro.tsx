import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { toast } from 'sonner'
import { aprobar, marcarCobro, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Cuenta, Frenados } from '../componentes/Cuenta'
import { Etiqueta } from '../componentes/Etiqueta'
import { Icono } from '../componentes/Icono'
import { Dialogo } from '../componentes/ui'
import { COBRO, ESTADO } from '../estados'
import { corteHablado, dia, metros, momento, pesos } from '../formato'

export function Cobro() {
  const { obra = '' } = useParams()
  return (
    <>
      <Link to="/cobros" className="-mt-3 inline-flex min-h-[44px] items-center gap-1.5 text-tinta-2 hover:text-tinta print:hidden"><Icono n="atras" /> Cobros</Link>
      <Con key={obra} datos={useDatos<T['Cobro']>(`/cobros/${obra}`)}>{(c) => <Vista c={c} />}</Con>
    </>
  )
}

function Vista({ c }: { c: T['Cobro'] }) {
  const E = COBRO[c.estado]
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3"><h1>Estado de pago, {c.nombre}</h1><Etiqueta tono={E.tono} icono={E.icono}>{E.nombre}</Etiqueta></div>
      <p className="mt-1.5 mb-6 text-tinta-2">{c.corte.nombre}. <span className="print:hidden">{corteHablado(c.corte.fecha)}. </span><span className="hidden print:inline">Corte del {c.corte.fecha.split('-').reverse().join('-')}. </span>Constructora: {c.constructora}</p>
      <Frenados frenados={c.frenados} />
      {c.observacion && <Observada o={c.observacion} />}

      <div className="grid grid-cols-[minmax(0,1fr)_360px] items-start gap-6 max-md:grid-cols-1 print:block">
        <div className="grid gap-6">
          <section className="panel p-6 max-sm:p-5 print:px-0">
            <h2>Qué entra</h2>
            {c.entra.length ? (
              <table className="cuenta mt-3">
                <thead><tr><th scope="col">Departamento y respaldo</th><th scope="col">Valor</th></tr></thead>
                <tbody>{c.entra.map((l) => <tr key={l.lote}><td><strong>{l.lote}</strong>, {metros(l.m2)}<span className="block text-chico text-tinta-2">Respaldo: {l.respaldo}</span></td><td>{pesos(l.bruto)}</td></tr>)}</tbody>
              </table>
            ) : <p className="mt-3">Todavía no hay departamentos terminados y con respaldo.</p>}
            <Cuenta c={c} />
          </section>
          {c.fuera.length > 0 && (
            <section className="panel p-6 max-sm:p-5 print:hidden">
              <h2>Qué queda fuera y por qué</h2>
              <ul className="mt-3 divide-y divide-linea">{c.fuera.map((l) => (
                <li key={l.lote} className="flex items-start gap-3 py-3">
                  <span className="mt-0.5 grid size-8 flex-none place-items-center rounded-control" style={{ background: ESTADO[l.estado].claro }}><Icono n={ESTADO[l.estado].icono} /></span>
                  <span><strong>{l.lote}</strong>, {metros(l.m2)}<span className="block text-tinta-2">{l.motivo}</span></span>
                </li>
              ))}</ul>
            </section>
          )}
        </div>
        <aside className="grid gap-6 print:hidden">
          <Pasos c={c} />
          {c.historial.length > 0 && (
            <section className="panel p-6 max-sm:p-5">
              <h2>Historia</h2>
              <ul className="mt-2 divide-y divide-linea">{c.historial.map((h, i) => (
                <li key={i} className="py-3"><strong>{COBRO[h.estado].nombre}</strong>{h.nota && <span className="block">{h.nota}</span>}<span className="block text-chico text-tinta-2">{h.quien}, {momento(h.creado_en)}</span></li>
              ))}</ul>
            </section>
          )}
        </aside>
      </div>
      <p className="mt-10 hidden print:block">Preparado con Catena. Monto estimado, sin IVA. {c.id ? '' : 'Borrador sin aprobar.'}</p>
    </>
  )
}

function Pasos({ c }: { c: T['Cobro'] }) {
  const accion = useAccion()
  const [abierto, abrir] = useState<'aprobar' | 'observar' | null>(null)
  const [nota, ponerNota] = useState('')
  const [lote, ponerLote] = useState('')
  // Antes de aprobar, el servidor puede no ofrecer pasos: el primero siempre es aprobar.
  const pasos = c.id ? c.siguientes : (['preparado'] as const)
  const cerrar = () => abrir(null)

  return (
    <section className="grid gap-2.5 panel p-6 max-sm:p-5">
      <h2>{c.id ? '¿Qué pasó con este cobro?' : 'Revisa y aprueba'}</h2>
      <p className="mb-1 text-tinta-2">{c.id ? (pasos.length ? 'Catena no le escribe a la constructora. Marca aquí cada paso.' : 'No queda nada por hacer.') : 'Al aprobar, el detalle queda fijo. Nadie le escribe a la constructora por ti.'}</p>
      {pasos.map((e) => {
        const esAprobar = e === 'preparado' || e === 'por_preparar'
        // Volver a aprobar y la observación son caminos secundarios: el botón lleno es para avanzar.
        const fuerte = e === pasos.find((x) => x !== 'observado' && (x !== 'preparado' || !c.id))
        return (
          <button key={e} type="button" disabled={accion.isPending || (esAprobar && !c.id && !c.neto)} className={`boton ${fuerte ? 'boton-fuerte' : ''}`}
            onClick={() => (esAprobar ? abrir('aprobar') : e === 'observado' ? abrir('observar') : accion.mutate(marcarCobro(c, e)))}>
            {esAprobar && !c.id ? COBRO.por_preparar.boton : COBRO[e].boton}
          </button>
        )
      })}
      <button type="button" className="boton" onClick={() => print()}>Imprimir o guardar PDF</button>

      <Dialogo abierto={abierto === 'aprobar'} alCambiar={cerrar} titulo={c.id ? 'Aprobar de nuevo' : `Aprobar ${pesos(c.neto)}`}
        detalle={c.id ? `El cobro de ${c.nombre} se arma otra vez con lo que está listo hoy.` : `Es el cobro de ${c.nombre}, ${c.corte.nombre}. El detalle queda fijo y después lo presentas tú.`}>
        <div className="mt-6 grid gap-2.5">
          <button type="button" className="boton boton-fuerte" disabled={accion.isPending} onClick={() => accion.mutate(aprobar(c), { onSettled: cerrar })}>{c.id ? 'Sí, aprobar de nuevo' : `Sí, aprobar ${pesos(c.neto)}`}</button>
          <button type="button" className="boton" onClick={cerrar}>Todavía no</button>
        </div>
      </Dialogo>
      <Dialogo abierto={abierto === 'observar'} alCambiar={cerrar} titulo="¿Qué observó la constructora?" detalle="Catena busca el respaldo y te prepara la respuesta.">
        <form className="mt-5 grid gap-2.5" onSubmit={(ev) => { ev.preventDefault(); accion.mutate(marcarCobro(c, 'observado', nota.trim(), lote || null)); cerrar() }}>
          <label htmlFor="lote">Departamento</label>
          <select id="lote" value={lote} onChange={(e) => ponerLote(e.target.value)}><option value="">Todo el cobro</option>{c.entra.map((l) => <option key={l.lote}>{l.lote}</option>)}</select>
          <label htmlFor="nota">Qué te dijeron</label>
          <textarea id="nota" required rows={3} maxLength={500} value={nota} onChange={(e) => ponerNota(e.target.value)} placeholder="Falta la foto del baño 2" />
          <button className="boton boton-fuerte mt-2">Guardar la observación</button>
        </form>
      </Dialogo>
    </section>
  )
}

function Observada({ o }: { o: T['Observacion'] }) {
  const copiar = () => navigator.clipboard.writeText(o.respuesta).then(() => toast('Respuesta copiada. Pégala en el correo o en WhatsApp.'), () => toast.error('No se pudo copiar. Mantén apretado el texto para copiarlo.'))
  return (
    <section className="my-6 border border-bloqueado bg-blanco p-6 print:hidden">
      <h2>La constructora observó {o.lote ? `el ${o.lote}` : 'el cobro'}</h2>
      <p className="mt-2">«{o.nota}»</p>
      <p className="mt-2 text-tinta-2">{o.respaldo ? `Respaldo guardado: ${o.respaldo}` : 'No hay un respaldo guardado para esto.'}</p>
      {o.evidencias.length > 0 && <ul className="mt-3 flex flex-wrap gap-2">{o.evidencias.map((e) => <li key={e.id}><a href={e.url} target="_blank" rel="noreferrer"><img src={e.url} alt={e.nota || `Foto subida ${dia(e.creado_en.slice(0, 10))}`} className="size-32 object-cover" /></a></li>)}</ul>}
      <h3 className="mt-4">Respuesta lista para copiar</h3>
      <p className="dicho whitespace-pre-wrap">{o.respuesta}</p>
      <button type="button" className="boton" onClick={copiar}>Copiar respuesta</button>
    </section>
  )
}
