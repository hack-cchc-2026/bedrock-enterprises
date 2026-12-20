import { useEffect, useState } from 'react'
import { ajustar, anotarImprevisto, quitarImprevisto, simular, useAccion, type T } from '../api'
import { fechaCorta, pct, pesos, plural } from '../formato'
import { entero } from './Cuadrilla'
import { Icono } from './Icono'
import { Dialogo } from './ui'

const dias = (n: number) => plural(Math.abs(n), 'día', 'días')

export function Estimacion({ o }: { o: T['Obra'] }) {
  const e = o.estimacion
  const d = e.dinero
  const accion = useAccion()
  return (
    <section id="estimacion" className="panel mt-6 scroll-mt-4">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-linea px-6 py-5 max-sm:px-4">
        <div><h2>Estimación</h2><p className="mt-1 text-acero-2">Se calcula de nuevo con cada avance, cambio e imprevisto.</p></div>
        <div className="flex flex-wrap gap-2.5"><Costos o={o} /><Anotar o={o} /></div>
      </div>

      {e.evaluacion && <Significa e={e.evaluacion} className="border-b border-linea px-6 py-4 max-sm:px-4" />}
      <div className="grid grid-cols-2 max-md:grid-cols-1">
        <div className="border-r border-linea px-6 py-5 max-md:border-r-0 max-md:border-b max-sm:px-4">
          <h3>Cuándo terminan</h3>
          {e.termino && e.desfase !== null ? <>
            <p className="cifra mt-2 text-cifra">{fechaCorta(e.termino)}</p>
            <p className="mt-1">{e.desfase === 0 ? 'Justo en la fecha del contrato.' : <><strong>{dias(e.desfase)} {e.desfase > 0 ? 'después' : 'antes'}</strong> de lo que dice el contrato.</>}</p>
            {e.dias !== null && e.dias_plan !== null && <p className="mt-3 text-acero-2">Al partir eran {e.dias_plan} días de trabajo. Hoy son <strong className="text-acero">{e.dias}</strong>.</p>}
          </> : <p className="mt-2">{o.faltan_m2 > 0 ? 'Así la obra no termina. Anota en Cuadrilla cuánto instala cada maestro.' : 'La instalación está terminada.'}</p>}
        </div>
        <div className="px-6 py-5 max-sm:px-4">
          <h3>{d && d.utilidad < 0 ? 'Cuánto perderías' : 'Cuánto ganarías'}</h3>
          {d ? <>
            <p className={`cifra mt-2 text-cifra ${d.utilidad < 0 ? 'text-bloqueado' : ''}`}>{pesos(Math.abs(d.utilidad))}</p>
            <p className="mt-1">{d.utilidad >= 0 && <>Es el <strong>{pct(d.margen)}</strong> del contrato. </>}Al partir esperabas ganar {pesos(d.plan)}, el {pct(d.plan_margen)}.</p>
            {d.dia_parado !== null && d.dia_parado > 0 && <p className="mt-3 text-acero-2">Cada día parado te cuesta <strong className="text-acero">{pesos(d.dia_parado)}</strong>.</p>}
          </> : <p className="mt-2">{e.faltan.length ? `Para calcularlo falta anotar ${e.faltan.join(', ')}.` : 'Falta una fecha de término para calcularlo.'}</p>}
        </div>
      </div>

      {e.avisos.map((a) => <p key={a} className="border-t border-linea bg-respaldo-c px-6 py-3 max-sm:px-4">{a}</p>)}

      <div className="border-t border-linea px-6 py-5 max-sm:px-4">
        <h3>Imprevistos</h3>
        {e.imprevistos.length ? (
          <ul className="mt-2 divide-y divide-linea">{e.imprevistos.map((x) => (
            <li key={x.id} className="grid grid-cols-[minmax(0,1fr)_auto_auto] items-center gap-x-6 gap-y-1 py-3 max-sm:grid-cols-[minmax(0,1fr)_auto]">
              <div><strong>{x.titulo}</strong><span className="block text-chico text-acero-2">{x.motivo && `${x.motivo.replace(/\.$/, '')}. `}{rango(x)}{x.quien && `. Lo avisó ${x.quien} por WhatsApp`}</span></div>
              <Efecto dias={x.dias} plata={x.plata} />
              {x.se_quita ? <button type="button" className="min-h-[44px] min-w-[112px] text-right underline underline-offset-4 max-sm:col-start-1 max-sm:text-left" aria-label={`Quitar: ${x.titulo}`} disabled={accion.isPending} onClick={() => accion.mutate(quitarImprevisto(o.codigo, x.id))}>Quitar</button>
                : <span className="min-w-[112px] text-right text-chico text-acero-2 max-sm:text-left">En el edificio</span>}
            </li>
          ))}</ul>
        ) : <p className="mt-2 text-acero-2">Todavía no hay ninguno anotado.</p>}
      </div>

      {d && <details className="border-t border-linea">
        <summary className="min-h-[48px] px-6 py-3 font-semibold max-sm:px-4">Ver de dónde sale la ganancia</summary>
        <div className="px-6 pb-5 max-sm:px-4"><table className="cuenta"><tbody>
          <tr><td>Contrato completo, sin IVA</td><td>{pesos(d.ingreso)}</td></tr>
          <tr><td>Pago a la cuadrilla, toda la obra</td><td>{pesos(-d.mano_obra)}</td></tr>
          <tr><td>Boletas ya registradas</td><td>{pesos(-d.gastado)}</td></tr>
          <tr><td>Materiales y gastos que faltan</td><td>{pesos(-d.por_gastar)}</td></tr>
          <tr><td>Multa por atraso</td><td>{pesos(-d.multa)}</td></tr>
          <tr className="total"><td>{d.utilidad < 0 ? 'Perderías' : 'Ganarías'}</td><td>{pesos(d.utilidad)}</td></tr>
        </tbody></table></div>
      </details>}
    </section>
  )
}

function rango(x: T['Imprevisto']) {
  if (x.hasta === x.desde) return `El ${fechaCorta(x.desde)}`
  if (x.hasta) return `Del ${fechaCorta(x.desde)} al ${fechaCorta(x.hasta)}`
  return x.tipo === 'renuncia' || x.tipo === 'refuerzo' ? `Desde el ${fechaCorta(x.desde)}` : `Desde el ${fechaCorta(x.desde)}, sigue sin resolver`
}

function Efecto({ dias: n, plata }: { dias: number | null; plata: number | null }) {
  return (
    <span className="text-right tabular-nums">
      <strong className="block">{!n ? 'No suma días' : `${n > 0 ? '+' : '−'}${dias(n)}`}</strong>
      {plata !== null && plata !== 0 && <span className={`block text-chico ${plata < 0 ? 'text-bloqueado' : 'text-listo'}`}>{plata > 0 ? '+' : ''}{pesos(plata)}</span>}
    </span>
  )
}

export const NIVEL = { rojo: { tono: 'bloqueado', icono: 'alto', fondo: 'bg-bloqueado-c' }, amarillo: { tono: 'respaldo', icono: 'reloj', fondo: 'bg-respaldo-c' }, verde: { tono: 'listo', icono: 'check', fondo: 'bg-listo-c' } } as const

/** Qué significa la cifra para esta obra. Las palabras las decide el servidor, igual que en WhatsApp. */
function Significa({ e, className = '' }: { e: T['Evaluacion']; className?: string }) {
  const n = NIVEL[e.nivel]
  return (
    <div className={`flex gap-3 ${n.fondo} ${className}`}>
      <Icono n={n.icono} className="mt-0.5 size-5" />
      <p><strong>{e.titulo}.</strong> {e.detalle}</p>
    </div>
  )
}

type Tipo = T['ImprevistoEntrada']['tipo']
const TIPOS: [Tipo, string][] = [
  ['cancha', 'No hay cancha en una zona'], ['falta', 'Un maestro no puede venir'], ['renuncia', 'Un maestro no sigue'], ['material', 'Falta material'],
  ['parada', 'No se puede trabajar en la obra'], ['rehacer', 'Hay que rehacer un trabajo'], ['refuerzo', 'Entra un maestro nuevo'],
]

function Anotar({ o }: { o: T['Obra'] }) {
  const accion = useAccion()
  const [abierto, abrir] = useState(false)
  const [tipo, ponerTipo] = useState<Tipo>('cancha')
  const [persona, ponerPersona] = useState('')
  const [nombre, ponerNombre] = useState('')
  const [lotes, ponerLotes] = useState<string[]>([])
  const [desde, ponerDesde] = useState(o.hoy)
  const [hasta, ponerHasta] = useState('')
  const [m2, ponerM2] = useState('')
  const [costo, ponerCosto] = useState('')
  const [motivo, ponerMotivo] = useState('')
  const [vista, ponerVista] = useState<T['Simulacion'] | string | null>(null)

  const alguien = tipo === 'falta' || tipo === 'renuncia'
  const conM2 = tipo === 'rehacer' || tipo === 'refuerzo'
  const conFin = tipo !== 'renuncia' && tipo !== 'rehacer'
  const n = Number(m2.replace(',', '.'))
  const completo = !!desde && (!alguien || !!persona) && (tipo !== 'cancha' || lotes.length > 0) && (!conM2 || n > 0) && (tipo !== 'refuerzo' || (!!nombre.trim() && costo.trim() !== '' && entero(costo) >= 0))
  const entrada: T['ImprevistoEntrada'] = {
    tipo, desde, motivo: motivo.trim(), lotes: tipo === 'cancha' ? lotes : [], persona: alguien ? persona : null, hasta: (conFin && hasta) || null,
    nombre: nombre.trim(), m2: conM2 ? n : null, costo: tipo === 'refuerzo' ? entero(costo) : null,
  }
  const clave = abierto && completo ? JSON.stringify({ ...entrada, motivo: '' }) : ''
  useEffect(() => {
    ponerVista(null)
    if (!clave) return
    let vigente = true
    const t = setTimeout(() => simular(o.codigo, JSON.parse(clave)).then((r) => vigente && ponerVista(r), (e: Error) => vigente && ponerVista(e.message)), 350)
    return () => { vigente = false; clearTimeout(t) }
  }, [clave, o.codigo])

  const pendientes = o.departamentos.filter((x) => x.pct < 100)
  function empezar() {
    ponerLotes([]); ponerPersona(''); ponerNombre(''); ponerDesde(o.hoy); ponerHasta(''); ponerM2(''); ponerCosto(''); ponerMotivo('')
    abrir(true)
  }
  return (
    <>
      <button type="button" className="boton boton-fuerte" onClick={empezar}>Anotar un imprevisto</button>
      <Dialogo abierto={abierto} alCambiar={abrir} titulo="¿Qué pasó?" detalle="Antes de guardarlo ves cuántos días y cuánta plata te cuesta.">
        <form className="mt-5 grid gap-2.5" onSubmit={(ev) => { ev.preventDefault(); if (completo) accion.mutate(anotarImprevisto(o.codigo, entrada), { onSuccess: () => abrir(false) }) }}>
          <label htmlFor="i-tipo">Imprevisto</label>
          <select id="i-tipo" value={tipo} onChange={(e) => ponerTipo(e.target.value as Tipo)}>{TIPOS.map(([t, texto]) => <option key={t} value={t}>{texto}</option>)}</select>
          {alguien && <><label htmlFor="i-quien" className="mt-2">Quién</label>
            <select id="i-quien" value={persona} onChange={(e) => ponerPersona(e.target.value)}><option value="">Elige</option>{o.cuadrilla.personas.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}</select></>}
          {tipo === 'cancha' && <fieldset className="mt-2"><legend>Departamentos que no están disponibles</legend>
            <div className="mt-2 flex flex-wrap gap-2">{pendientes.map((x) => (
              <button key={x.lote} type="button" aria-pressed={lotes.includes(x.lote)} onClick={() => ponerLotes((l) => (l.includes(x.lote) ? l.filter((y) => y !== x.lote) : [...l, x.lote]))}
                className="min-h-[44px] rounded-[4px] border border-losa px-3.5 font-semibold aria-pressed:border-acero aria-pressed:bg-acero aria-pressed:text-blanco">{x.lote}</button>
            ))}</div></fieldset>}
          {tipo === 'refuerzo' && <><label htmlFor="i-nombre" className="mt-2">Cómo se llama</label><input id="i-nombre" maxLength={60} value={nombre} onChange={(e) => ponerNombre(e.target.value)} /></>}
          {conM2 && <><label htmlFor="i-m2" className="mt-2">{tipo === 'rehacer' ? 'm² que hay que rehacer' : 'm² que instala por día'}</label><input id="i-m2" inputMode="decimal" maxLength={7} value={m2} onChange={(e) => ponerM2(e.target.value)} /></>}
          {tipo === 'refuerzo' && <><label htmlFor="i-costo" className="mt-2">Cuánto le pagarías por día</label><input id="i-costo" inputMode="numeric" maxLength={11} value={costo} onChange={(e) => ponerCosto(e.target.value)} /></>}
          <div className={`mt-2 grid gap-3 ${conFin ? 'grid-cols-2 max-sm:grid-cols-1' : ''}`}>
            <div><label htmlFor="i-desde">{conFin ? 'Primer día' : 'Qué día'}</label><input id="i-desde" type="date" value={desde} onChange={(e) => ponerDesde(e.target.value)} className="mt-1.5" /></div>
            {conFin && <div><label htmlFor="i-hasta">Último día, si lo sabes</label><input id="i-hasta" type="date" min={desde} value={hasta} onChange={(e) => ponerHasta(e.target.value)} className="mt-1.5" /></div>}
          </div>
          <label htmlFor="i-motivo" className="mt-2">Motivo</label>
          <input id="i-motivo" maxLength={200} value={motivo} onChange={(e) => ponerMotivo(e.target.value)} placeholder="La constructora no entregó el piso 3" />
          <div className="mt-2 border-y border-linea py-4" aria-live="polite">
            {typeof vista === 'string' ? <p className="text-bloqueado">{vista}</p> : vista ? <>
              <p>Terminarían el <strong>{fechaCorta(vista.despues)}</strong>{vista.despues === vista.antes ? ', igual que ahora' : `, en vez del ${fechaCorta(vista.antes)}`}. {vista.dias === 0 ? 'No suma días de trabajo.' : <><strong>{dias(vista.dias)} de trabajo</strong> {vista.dias > 0 ? 'más' : 'menos'}.</>}</p>
              {vista.plata !== null && vista.utilidad !== null && <p className="mt-1">{vista.plata === 0 ? 'Tu ganancia no cambia.' : <>{vista.plata < 0 ? 'Te cuesta' : 'Ganas'} <strong>{pesos(Math.abs(vista.plata))}</strong>{vista.plata > 0 && ' más'}. Quedarías {vista.utilidad < 0 ? 'perdiendo' : 'ganando'} {pesos(Math.abs(vista.utilidad))}.</>}</p>}
              {vista.evaluacion && <Significa e={vista.evaluacion} className="mt-3 px-4 py-3" />}
              {tipo === 'cancha' && vista.dias === 0 && <p className="mt-1 text-acero-2">Pueden seguir en los otros departamentos.</p>}
              {conFin && !hasta && tipo !== 'refuerzo' && <p className="mt-1 text-acero-2">Sin último día, se cuenta hasta hoy y va subiendo hasta que lo resuelvas.</p>}
            </> : <p className="text-acero-2">{completo ? 'Calculando…' : 'Completa los datos para ver cuánto te cuesta.'}</p>}
          </div>
          <button className="boton boton-fuerte mt-1" disabled={!completo || accion.isPending || typeof vista === 'string'}>Guardar el imprevisto</button>
        </form>
      </Dialogo>
    </>
  )
}

function Costos({ o }: { o: T['Obra'] }) {
  const p = o.estimacion.parametros
  const accion = useAccion()
  const [abierto, abrir] = useState(false)
  const [sabado, ponerSabado] = useState(p.sabado)
  const [feriados, ponerFeriados] = useState(p.feriados)
  const [gasto, ponerGasto] = useState('')
  const [material, ponerMaterial] = useState('')
  const sirve = gasto.trim() !== '' && material.trim() !== '' && entero(gasto) >= 0 && entero(material) >= 0
  const casilla = (id: string, texto: string, valor: boolean, poner: (b: boolean) => void) => (
    <label htmlFor={id} className="flex min-h-[44px] items-center gap-3"><input id={id} type="checkbox" checked={valor} onChange={(e) => poner(e.target.checked)} className="size-6! min-h-0! flex-none accent-acero" />{texto}</label>
  )
  return (
    <>
      <button type="button" className="boton" onClick={() => { ponerSabado(p.sabado); ponerFeriados(p.feriados); ponerGasto(String(p.gasto_dia ?? '')); ponerMaterial(String(p.material_m2 ?? '')); abrir(true) }}>Costos y calendario</button>
      <Dialogo abierto={abierto} alCambiar={abrir} titulo="Costos y calendario" detalle="Lo que le pagas a cada persona se cambia en Cuadrilla. El precio y la multa, en Contrato.">
        <form className="mt-5 grid gap-2.5" onSubmit={(ev) => { ev.preventDefault(); if (sirve) accion.mutate(ajustar(o, { sabado, feriados, gasto_dia: entero(gasto), material_m2: entero(material) }), { onSuccess: () => abrir(false) }) }}>
          {casilla('c-sabado', 'Se trabaja los sábados', sabado, ponerSabado)}
          {casilla('c-feriados', 'No se trabaja los feriados', feriados, ponerFeriados)}
          <label htmlFor="c-gasto" className="mt-2">Gastos por día: traslado, herramientas, colación</label>
          <input id="c-gasto" inputMode="numeric" maxLength={11} value={gasto} onChange={(e) => ponerGasto(e.target.value)} />
          <label htmlFor="c-material" className="mt-2">Materiales que pones tú, por m²</label>
          <input id="c-material" inputMode="numeric" maxLength={11} value={material} onChange={(e) => ponerMaterial(e.target.value)} />
          <button className="boton boton-fuerte mt-3" disabled={!sirve || accion.isPending}>Guardar</button>
        </form>
      </Dialogo>
    </>
  )
}
