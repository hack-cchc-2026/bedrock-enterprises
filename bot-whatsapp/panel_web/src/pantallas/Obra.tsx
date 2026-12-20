import { Link, useParams, useSearchParams } from 'react-router'
import { resolver, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Contrato } from '../componentes/Contrato'
import { Cuadrilla } from '../componentes/Cuadrilla'
import { Cuenta } from '../componentes/Cuenta'
import { DetalleDepartamento } from '../componentes/DetalleDepartamento'
import { Edificio, Leyenda } from '../componentes/Edificio'
import { Estimacion } from '../componentes/Estimacion'
import { Etapas } from '../componentes/Etapas'
import { Etiqueta } from '../componentes/Etiqueta'
import { Icono } from '../componentes/Icono'
import { Mensajes } from '../componentes/Mensajes'
import { Planta } from '../componentes/Planta'
import { COBRO, PLAZO, porPiso } from '../estados'
import { dia, momento, pct, pesos, plural } from '../formato'

export function Obra() {
  const { codigo = '' } = useParams()
  return (
    <>
      <Link to="/obras" className="-mt-3 inline-flex min-h-[44px] items-center gap-1.5 text-tinta-2 hover:text-tinta"><Icono n="atras" /> Mis obras</Link>
      <Con key={codigo} datos={useDatos<T['Obra']>(`/obras/${codigo}`)}>{(o) => <Vista o={o} />}</Con>
    </>
  )
}

const ORDEN: T['Casilla']['estado'][] = ['respaldo', 'ejecucion', 'bloqueado', 'listo', 'pendiente', 'reconocido']
const PESTANAS = { edificio: 'Edificio', fechas: 'Fecha y ganancia', cobro: 'Cobro', equipo: 'Equipo', contrato: 'Contrato', mensajes: 'Mensajes' }
type Pestana = keyof typeof PESTANAS
const GRUPO = 'flex gap-1 rounded-control bg-noche-2 p-1'
const OPCION = 'min-h-9 rounded-[7px] px-3.5 text-chico font-semibold text-noche-4 transition-colors hover:text-blanco aria-pressed:bg-blanco aria-pressed:text-noche'

function Vista({ o }: { o: T['Obra'] }) {
  const [params, cambiar] = useSearchParams()
  const poner = (clave: string, valor: string) => cambiar((p) => { p.set(clave, valor); return p }, { replace: true, preventScrollReset: true })
  const pedida = params.get('ver') as Pestana | null
  const ver = pedida && pedida in PESTANAS ? pedida : 'edificio'
  const plazo = PLAZO[o.plazo]
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div><h1>{o.nombre}</h1><p className="mt-1 text-tinta-2">{o.constructora}</p></div>
        <Etiqueta tono={plazo.tono} icono={plazo.icono}>{plazo.nombre}</Etiqueta>
      </div>
      <div role="tablist" aria-label="Partes de la obra" className="mt-5 mb-6 flex gap-6 overflow-x-auto overflow-y-hidden [scrollbar-width:none] border-b border-linea">
        {(Object.keys(PESTANAS) as Pestana[]).map((k) => (
          <button key={k} type="button" role="tab" id={`t-${k}`} aria-selected={k === ver} aria-controls="parte" onClick={() => poner('ver', k)}
            className="-mb-px min-h-[46px] flex-none border-b-2 border-transparent font-medium text-tinta-2 -outline-offset-3 transition-colors hover:text-tinta aria-selected:border-cobalto aria-selected:text-cobalto">{PESTANAS[k]}</button>
        ))}
      </div>
      <div role="tabpanel" id="parte" aria-labelledby={`t-${ver}`}>
        {ver === 'edificio' && <Avances o={o} lote={params.get('depto')} plano={o.tiene_plano && params.get('vista') === 'plano'} poner={poner} />}
        {ver === 'fechas' && <Estimacion o={o} />}
        {ver === 'cobro' && <PorCobrar o={o} />}
        {ver === 'equipo' && <Cuadrilla o={o} />}
        {ver === 'contrato' && <Contrato o={o} />}
        {ver === 'mensajes' && <section className="panel overflow-hidden"><Mensajes filas={o.actividad} primeros={8} /></section>}
      </div>
    </>
  )
}

function Avances({ o, lote, plano, poner }: { o: T['Obra']; lote: string | null; plano: boolean; poner: (clave: string, valor: string) => void }) {
  const deptos = o.departamentos
  const accion = useAccion()
  const d = deptos.find((x) => x.lote === lote) ?? ORDEN.flatMap((e) => deptos.filter((x) => x.estado === e))[0]
  if (!d) return <p>Esta obra no tiene departamentos</p>
  function elegir(l: string) {
    poner('depto', l)
    // En el celular el detalle queda debajo del edificio
    if (matchMedia('(width < 1181px)').matches) requestAnimationFrame(() => document.getElementById('detalle')?.scrollIntoView({ block: 'start' }))
  }
  return (
    <>
      <div className="grid grid-cols-[minmax(0,1fr)_348px] overflow-hidden rounded-tarjeta border border-linea max-lg:grid-cols-1">
        <section aria-label="Edificio" className="flex flex-col bg-noche p-6 text-blanco max-sm:p-4">
          <div className="mb-5 flex flex-wrap justify-between gap-3">
            <div><p className="cifra text-cifra">{pct(o.avance_pct)}</p><p className="text-chico text-noche-4">Hoy debería ir en {pct(o.esperado_pct)}</p></div>
            <div className="flex flex-wrap items-start gap-2.5">
              {plano && <div className={GRUPO} role="group" aria-label="Piso">{porPiso(deptos).toReversed().map(([p, lotes]) => <button key={p} type="button" aria-pressed={p === d.piso} aria-label={`Piso ${p}`} onClick={() => poner('depto', lotes[0]!)} className={OPCION}>{p}</button>)}</div>}
              {o.tiene_plano && <div className={GRUPO} role="group" aria-label="Forma de ver el avance">{(['edificio', 'plano'] as const).map((v) => <button key={v} type="button" aria-pressed={(v === 'plano') === plano} onClick={() => poner('vista', v)} className={OPCION}>{v === 'plano' ? 'Plano' : 'Edificio'}</button>)}</div>}
            </div>
          </div>
          <div className="my-auto">{plano ? <Planta deptos={deptos.filter((x) => x.piso === d.piso)} piso={d.piso} elegido={d.lote} alElegir={elegir} /> : <Edificio deptos={deptos} elegido={d.lote} alElegir={elegir} />}</div>
          <div className="mt-5"><Leyenda noche /></div>
        </section>
        <DetalleDepartamento key={d.lote} obra={o.codigo} maestro={o.maestro} d={d} />
      </div>
      {o.problemas.length > 0 && (
        <section className="panel mt-6 p-6 max-sm:p-5">
          <h2>Problemas abiertos</h2>
          <ul className="mt-2 divide-y divide-linea">{o.problemas.map((p) => (
            <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 py-3"><div><strong>{p.texto}</strong><p className="text-chico text-tinta-2">{p.quien}, {momento(p.creado_en)}</p></div>
              <button type="button" className="boton" disabled={accion.isPending} onClick={() => accion.mutate(resolver(p.id, o.codigo))}>Ya está resuelto</button></li>
          ))}</ul>
        </section>
      )}
    </>
  )
}

function PorCobrar({ o }: { o: T['Obra'] }) {
  return (
    <>
      <Etapas etapas={o.etapas} />
      <section className="panel max-w-[680px] p-6 max-sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3"><h2>Corte {dia(o.corte.fecha)}</h2><Etiqueta tono={COBRO[o.cobro.estado].tono} icono={COBRO[o.cobro.estado].icono}>{COBRO[o.cobro.estado].nombre}</Etiqueta></div>
        <Cuenta c={o.cobro} />
        {o.cobro.trabado > 0 && <p className="mt-3">Con las fotos que faltan sumas <strong>{pesos(o.cobro.trabado)}</strong></p>}
        <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2">
          <Link to={`/cobros/${o.codigo}`} className="boton boton-fuerte">{o.cobro.id ? 'Ver cobro' : 'Revisar cobro'}</Link>
          {o.gastos.cantidad > 0 && <Link to="/gastos" className="inline-flex min-h-[44px] items-center text-tinta-2 underline underline-offset-4 hover:text-tinta">{pesos(o.gastos.total)} en {plural(o.gastos.cantidad, 'boleta', 'boletas')}</Link>}
        </div>
      </section>
    </>
  )
}
