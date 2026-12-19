import { Link, useParams, useSearchParams } from 'react-router'
import { resolver, useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Cuenta } from '../componentes/Cuenta'
import { DetalleDepartamento } from '../componentes/DetalleDepartamento'
import { Edificio, Leyenda } from '../componentes/Edificio'
import { Etapas } from '../componentes/Etapas'
import { Etiqueta } from '../componentes/Etiqueta'
import { Avance } from '../componentes/FilaObra'
import { Icono } from '../componentes/Icono'
import { Planta } from '../componentes/Planta'
import { COBRO, PLAZO, porPiso } from '../estados'
import { dia, metros, momento, pct, pesos, plural } from '../formato'

export function Obra() {
  const { codigo = '' } = useParams()
  return (
    <>
      <Link to="/obras" className="inline-flex min-h-[48px] items-center gap-2 text-acero-2"><Icono n="atras" /> Mis obras</Link>
      <Con key={codigo} datos={useDatos<T['Obra']>(`/obras/${codigo}`)}>{(o) => <Vista o={o} />}</Con>
    </>
  )
}

const ORDEN: T['Casilla']['estado'][] = ['respaldo', 'ejecucion', 'bloqueado', 'listo', 'pendiente', 'reconocido']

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
    if (matchMedia('(width < 901px)').matches) requestAnimationFrame(() => document.getElementById('detalle')?.scrollIntoView({ block: 'start' }))
  }
  const plazo = PLAZO[o.plazo]
  const ancla = deptos.filter((x) => x.piso === d.piso)

  return (
    <>
      <h1>{o.nombre}</h1>
      <p className="text-acero-2">{o.descripcion}. Constructora: {o.constructora}</p>
      <Etapas etapas={o.etapas} />

      <div className="grid grid-cols-[minmax(0,1fr)_330px] items-start gap-7 max-md:grid-cols-1">
        <section>
          <div className="mb-3.5 flex flex-wrap items-center justify-between gap-3">
            <h2>{plano ? `Así va el piso ${d.piso}` : 'Así va el edificio'}</h2>
            {o.tiene_plano && (
              <div className="flex overflow-hidden rounded-[6px] border-2 border-acero bg-blanco" role="group" aria-label="Forma de ver el avance">
                {(['edificio', 'plano'] as const).map((v) => (
                  <button key={v} type="button" aria-pressed={(v === 'plano') === plano} onClick={() => poner('vista', v)}
                    className="min-h-[48px] px-[18px] font-semibold -outline-offset-3 aria-pressed:bg-acero aria-pressed:text-blanco">{v === 'plano' ? 'Plano' : 'Edificio'}</button>
                ))}
              </div>
            )}
          </div>
          {plano ? (
            <>
              <div className="mb-3 flex gap-2" role="group" aria-label="Piso">
                {porPiso(deptos).map(([p, lotes]) => <button key={p} type="button" aria-pressed={p === d.piso} onClick={() => poner('depto', lotes[0]!)} className="boton min-h-[48px] px-4 aria-pressed:bg-acero aria-pressed:text-blanco">Piso {p}</button>)}
              </div>
              <Planta deptos={ancla} piso={d.piso} elegido={d.lote} alElegir={elegir} />
            </>
          ) : <Edificio deptos={deptos} elegido={d.lote} alElegir={elegir} />}
          <Leyenda />
        </section>
        <DetalleDepartamento key={d.lote} obra={o.codigo} maestro={o.maestro} d={d} />
      </div>

      <div className="mt-9 grid grid-cols-2 items-start gap-7 max-md:grid-cols-1">
        <section className="bg-blanco p-6">
          <h2>Cobro de este corte</h2>
          <p className="mt-1 text-acero-2">{o.corte.nombre}, {dia(o.corte.fecha)}. {COBRO[o.cobro.estado].nombre}.</p>
          <Cuenta c={o.cobro} />
          {o.cobro.trabado > 0 && <p className="mt-3">Faltan respaldos por <strong>{pesos(o.cobro.trabado)}</strong> más.</p>}
          <Link to={`/cobros/${o.codigo}`} className={`boton mt-[18px] ${d.estado === 'respaldo' && !d.en_cobro ? '' : 'boton-fuerte'}`}>Revisar cobro</Link>
        </section>

        <section className="bg-blanco p-6">
          <h2 className="mb-3">Plazo</h2>
          <Etiqueta tono={plazo.tono} icono={plazo.icono}>{plazo.nombre}</Etiqueta>
          <Avance hecho={o.avance_pct} debe={o.esperado_pct} />
          <p>Va en <strong>{pct(o.avance_pct)}</strong> y a esta fecha debería ir en <strong>{pct(o.esperado_pct)}</strong>, la marca naranja.</p>
          {o.faltan_m2 > 0
            ? <p className="mt-3">Para terminar {dia(o.termino)} hay que instalar <strong className="cifra text-h2">{metros(o.meta_dia_m2)}</strong> por día, de lunes a viernes. Faltan {metros(o.faltan_m2)}.</p>
            : <p className="mt-3">No falta nada por instalar.</p>}
        </section>

        <section className="bg-blanco p-6">
          <h2>Problemas abiertos</h2>
          {o.problemas.length ? (
            <ul className="divide-y divide-linea">{o.problemas.map((p) => (
              <li key={p.id} className="py-3.5"><p><Icono n="caja" /> <strong>{p.texto}</strong></p>
                <p className="mb-2.5 text-chico text-acero-2">Lo avisó {p.quien}, {momento(p.creado_en)}</p>
                <button type="button" className="boton" disabled={accion.isPending} onClick={() => accion.mutate(resolver(p.id, o.codigo))}>Ya está resuelto</button></li>
            ))}</ul>
          ) : <p className="mt-3 text-acero-2">Nadie ha avisado problemas sin resolver.</p>}
        </section>

        <section className="bg-blanco p-6">
          <h2>Quién reportó hoy</h2>
          {o.reportaron_hoy.length ? (
            <ul className="divide-y divide-linea">{o.reportaron_hoy.map((r) => <li key={r.nombre} className="py-3"><strong>{r.nombre}</strong>, {r.oficio}<span className="block text-chico text-acero-2">Último mensaje {momento(r.ultimo_en)}</span></li>)}</ul>
          ) : <p className="mt-3 text-acero-2">Hoy todavía no reporta nadie.</p>}
          <p className="mt-4 border-t border-linea pt-4">{o.gastos.cantidad
            ? <>Gastos de la obra: <strong>{pesos(o.gastos.total)}</strong> en {plural(o.gastos.cantidad, 'boleta', 'boletas')}.</>
            : 'Esta obra no tiene boletas.'} <Link to="/gastos" className="inline-flex min-h-[48px] items-center underline">Ver gastos</Link></p>
        </section>
      </div>

      <section className="mt-9">
        <h2>Lo último por WhatsApp</h2>
        {o.actividad.length ? (
          <ul className="mt-3 grid gap-2.5">{o.actividad.map((a) => (
            <li key={a.id} className={`bg-blanco px-[22px] py-4 ${a.frenado ? 'border-l-8 border-respaldo' : ''}`}>
              <div className="dicho mt-0"><p>«{a.texto}»</p><p className="text-chico text-acero-2">{a.quien}, {momento(a.creado_en)}</p></div>
              <p>{a.resultado}</p>
            </li>
          ))}</ul>
        ) : <p className="mt-3 text-acero-2">Todavía no llegan mensajes. Cuando un maestro escriba por WhatsApp, aparece aquí.</p>}
      </section>
    </>
  )
}
