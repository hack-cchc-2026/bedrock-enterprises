import { Link, useParams, useSearchParams } from 'react-router'
import { resolver, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Contrato } from '../componentes/Contrato'
import { Cuadrilla } from '../componentes/Cuadrilla'
import { Cuenta } from '../componentes/Cuenta'
import { DetalleDepartamento } from '../componentes/DetalleDepartamento'
import { Edificio, Leyenda } from '../componentes/Edificio'
import { Etapas } from '../componentes/Etapas'
import { Etiqueta } from '../componentes/Etiqueta'
import { Avance } from '../componentes/FilaObra'
import { Icono } from '../componentes/Icono'
import { Mensajes } from '../componentes/Mensajes'
import { Planta } from '../componentes/Planta'
import { COBRO, PLAZO, porPiso } from '../estados'
import { dia, fechaCorta, metros, momento, pct, pesos, plural } from '../formato'

export function Obra() {
  const { codigo = '' } = useParams()
  return (
    <>
      <Link to="/obras" className="-mt-3 inline-flex min-h-[44px] items-center gap-1.5 text-acero-2 hover:text-acero"><Icono n="atras" /> Mis obras</Link>
      <Con key={codigo} datos={useDatos<T['Obra']>(`/obras/${codigo}`)}>{(o) => <Vista o={o} />}</Con>
    </>
  )
}

const ORDEN: T['Casilla']['estado'][] = ['respaldo', 'ejecucion', 'bloqueado', 'listo', 'pendiente', 'reconocido']
const PESTANA = 'min-h-[44px] px-4 font-semibold text-niebla -outline-offset-3 aria-pressed:bg-blanco aria-pressed:text-acero'

function Vista({ o }: { o: T['Obra'] }) {
  const [params, cambiar] = useSearchParams()
  const accion = useAccion()
  const deptos = o.departamentos
  const d = deptos.find((x) => x.lote === params.get('depto')) ?? ORDEN.flatMap((e) => deptos.filter((x) => x.estado === e))[0]
  if (!d) return <p>Esta obra no tiene departamentos.</p>
  const plano = o.tiene_plano && params.get('vista') === 'plano'
  const poner = (clave: string, valor: string) => cambiar((p) => { p.set(clave, valor); return p }, { replace: true, preventScrollReset: true })
  function elegir(lote: string) {
    poner('depto', lote)
    // En el celular el detalle queda debajo del edificio.
    if (matchMedia('(width < 1181px)').matches) requestAnimationFrame(() => document.getElementById('detalle')?.scrollIntoView({ block: 'start' }))
  }
  const plazo = PLAZO[o.plazo]

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div><h1>{o.nombre}</h1><p className="mt-1.5 text-acero-2">{o.descripcion}. Constructora: {o.constructora}</p>
          <button type="button" className="min-h-[44px] font-semibold underline underline-offset-4" onClick={() => document.getElementById('contrato')?.scrollIntoView({ block: 'start' })}>Ver contrato</button></div>
        <Etiqueta tono={plazo.tono} icono={plazo.icono}>{plazo.nombre}</Etiqueta>
      </div>
      <Etapas etapas={o.etapas} />

      <div className="grid grid-cols-[minmax(0,1fr)_336px] border border-linea max-lg:grid-cols-1">
        <section className="flex flex-col bg-acero p-6 text-blanco max-sm:p-4">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2>{plano ? `Piso ${d.piso}` : 'Así va el edificio'}</h2>
            <div className="flex flex-wrap gap-2.5">
              {plano && <div className="flex overflow-hidden rounded-[4px] border border-veta" role="group" aria-label="Piso">
                {porPiso(deptos).toReversed().map(([p, lotes]) => <button key={p} type="button" aria-pressed={p === d.piso} aria-label={`Piso ${p}`} onClick={() => poner('depto', lotes[0]!)} className={PESTANA}>{p}</button>)}
              </div>}
              {o.tiene_plano && <div className="flex overflow-hidden rounded-[4px] border border-veta" role="group" aria-label="Forma de ver el avance">
                {(['edificio', 'plano'] as const).map((v) => <button key={v} type="button" aria-pressed={(v === 'plano') === plano} onClick={() => poner('vista', v)} className={PESTANA}>{v === 'plano' ? 'Plano' : 'Edificio'}</button>)}
              </div>}
            </div>
          </div>
          <div className="my-auto">{plano ? <Planta deptos={deptos.filter((x) => x.piso === d.piso)} piso={d.piso} elegido={d.lote} alElegir={elegir} /> : <Edificio deptos={deptos} elegido={d.lote} alElegir={elegir} />}</div>
          <div className="mt-5"><Leyenda noche /></div>
        </section>
        <DetalleDepartamento key={d.lote} obra={o.codigo} maestro={o.maestro} d={d} />
      </div>

      <div className="mt-6 grid grid-cols-2 gap-6 max-md:grid-cols-1">
        <section className="panel p-6 max-sm:p-5">
          <h2>Cobro de este corte</h2>
          <p className="mt-1 text-acero-2">{o.corte.nombre}, {dia(o.corte.fecha)}. {COBRO[o.cobro.estado].nombre}.</p>
          <Cuenta c={o.cobro} />
          {o.cobro.trabado > 0 && <p className="mt-3">Faltan respaldos por <strong>{pesos(o.cobro.trabado)}</strong> más.</p>}
          <Link to={`/cobros/${o.codigo}`} className={`boton mt-5 ${d.estado === 'respaldo' && !d.en_cobro ? '' : 'boton-fuerte'}`}>{o.cobro.id ? 'Ver cobro' : 'Revisar cobro'}</Link>
        </section>

        <div className="grid gap-6">
          <section className="panel p-6 max-sm:p-5">
            <h2>Plazo</h2>
            <p className="mt-3">Va en <strong>{pct(o.avance_pct)}</strong> y hoy debería ir en <strong>{pct(o.esperado_pct)}</strong>, la marca naranja.</p>
            <Avance hecho={o.avance_pct} debe={o.esperado_pct} />
            {o.faltan_m2 > 0 && <Ritmo o={o} />}
          </section>
          <section className="panel p-6 max-sm:p-5">
            <h2>Problemas abiertos</h2>
            {o.problemas.length ? (
              <ul className="mt-2 divide-y divide-linea">{o.problemas.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 py-3"><div><strong>{p.texto}</strong><p className="text-chico text-acero-2">Lo avisó {p.quien}, {momento(p.creado_en)}</p></div>
                  <button type="button" className="boton" disabled={accion.isPending} onClick={() => accion.mutate(resolver(p.id, o.codigo))}>Ya está resuelto</button></li>
              ))}</ul>
            ) : <p className="mt-2 text-acero-2">Nadie ha avisado problemas sin resolver.</p>}
          </section>
        </div>
      </div>

      <Cuadrilla o={o} />
      <Contrato o={o} />

      <div className="mt-6 grid grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)] items-start gap-6 max-lg:grid-cols-1">
        <section className="panel">
          <h2 className="px-6 pt-5 pb-3 max-sm:px-4">Lo último por WhatsApp</h2>
          <Mensajes filas={o.actividad} primeros={4} />
        </section>
        <section className="panel p-6 max-sm:p-5">
          <h2>Quién reportó hoy</h2>
          {o.reportaron_hoy.length ? (
            <ul className="mt-2 divide-y divide-linea">{o.reportaron_hoy.map((r) => <li key={r.nombre} className="py-3"><strong>{r.nombre}</strong>, {r.oficio}<span className="block text-chico text-acero-2">Último mensaje {momento(r.ultimo_en)}</span></li>)}</ul>
          ) : <p className="mt-2 text-acero-2">Hoy todavía no reporta nadie.</p>}
          <p className="mt-3 border-t border-linea pt-3">{o.gastos.cantidad
            ? <>Gastos de la obra: <strong>{pesos(o.gastos.total)}</strong> en {plural(o.gastos.cantidad, 'boleta', 'boletas')}.</>
            : 'Esta obra no tiene boletas.'} <Link to="/gastos" className="inline-flex min-h-[44px] items-center font-semibold underline underline-offset-4">Ver gastos</Link></p>
        </section>
      </div>
    </>
  )
}

function Ritmo({ o }: { o: T['Obra'] }) {
  const { m2_dia, termino, desfase, dias_con_avance } = o.ritmo
  const d = Math.abs(desfase ?? 0)
  return (
    <>
      <table className="cuenta">
        <thead><tr><th scope="col"><span className="sr-only">Dato</span></th><th scope="col">Por día hábil</th><th scope="col">Termina</th></tr></thead>
        <tbody>
          <tr><td>Para cumplir</td><td className="text-right"><strong>{metros(o.meta_dia_m2)}</strong></td><td><strong>{fechaCorta(o.termino)}</strong></td></tr>
          {m2_dia !== null && termino && <tr><td>Al ritmo que llevan</td><td className="text-right"><strong>{metros(m2_dia)}</strong></td><td><strong>{fechaCorta(termino)}</strong></td></tr>}
        </tbody>
      </table>
      <p className={`mt-2 ${(desfase ?? 0) > 0 ? 'bg-respaldo-c -mx-3 px-3 py-2' : ''}`}>{termino
        ? d ? <>Terminarían <strong>{plural(d, 'día', 'días')} {desfase! > 0 ? 'después' : 'antes'}</strong> de lo pactado.</> : 'Terminarían justo en la fecha pactada.'
        : 'Con tres días de avance anotado, Catena calcula cuándo terminarían.'}</p>
      <p className="mt-2 text-chico text-acero-2">Faltan {metros(o.faltan_m2)}.{termino && ` Es el promedio de toda la cuadrilla desde que partió la obra, con avance anotado en ${plural(dias_con_avance, 'día', 'días')}.`}</p>
    </>
  )
}
