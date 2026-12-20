import { useState } from 'react'
import { cambiarContrato, useAccion, type T } from '../api'
import { fechaLarga, metros, pesos, plural } from '../formato'
import { Etiqueta } from './Etiqueta'
import { Dialogo } from './ui'

type Campo = T['Condicion']['campo']
const AYUDA: Record<Campo, string> = {
  precio_m2: 'Precio por m², sin IVA', devolucion_pct: 'Porcentaje del anticipo', retencion_pct: 'Porcentaje de retención',
  termino: 'Nueva fecha de término', pago: 'Cuándo pagan', multa: 'Multa por día de atraso, en por mil del contrato', vanos: 'Cómo se miden puertas y ventanas', materiales: 'Quién pone los materiales',
}

export function Contrato({ o }: { o: T['Obra'] }) {
  const { versiones, m2, departamentos } = o.contrato
  const [elegida, elegir] = useState<number | null>(null)
  const v = versiones.find((x) => x.numero === elegida) ?? versiones.at(-1)!
  const grupo = (titulo: string, usos: T['Condicion']['uso'][]) => (
    <section>
      <h3 className="mt-6">{titulo}</h3>
      <dl className="mt-2 divide-y divide-linea border-y border-linea">
        {usos.includes('cobro') && <Dato nombre="Superficie" valor={`${metros(m2)} en ${plural(departamentos, 'departamento', 'departamentos')}`} />}
        {v.condiciones.filter((c) => usos.includes(c.uso)).map((c) => <Dato key={c.campo} nombre={c.nombre} valor={c.valor} antes={c.antes} />)}
        {usos.includes('cobro') && <Dato nombre="Total, sin IVA" valor={pesos(v.total)} />}
      </dl>
    </section>
  )

  return (
    <section className="panel overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-linea px-6 py-5 max-sm:px-4">
        <div><h2>Contrato</h2><p className="mt-1 text-tinta-2">{versiones.length > 1 ? `El original y ${plural(versiones.length - 1, 'cambio', 'cambios')} con ${o.constructora}.` : `El original con ${o.constructora}. No ha tenido cambios.`}</p></div>
        <Registrar o={o} alGuardar={() => elegir(null)} />
      </div>
      <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)] max-md:grid-cols-1">
        <ol className="border-r border-linea max-md:border-r-0 max-md:border-b">
          {versiones.map((x) => (
            <li key={x.numero} className="border-b border-linea last:border-b-0 md:last:border-b">
              <button type="button" aria-pressed={x === v} onClick={() => elegir(x.numero)}
                className="block w-full border-l-4 border-transparent px-5 py-4 text-left -outline-offset-3 hover:bg-porcelana aria-pressed:border-tinta aria-pressed:bg-porcelana max-sm:px-3">
                <span className="flex flex-wrap items-center justify-between gap-2"><strong>{x.nombre}</strong>{x.vigente && <Etiqueta tono="listo" icono="check">Vigente</Etiqueta>}</span>
                <span className="block text-chico text-tinta-2">{fechaLarga(x.fecha)}</span>
                {x.motivo && <span className="mt-1.5 block">{x.motivo}</span>}
              </button>
            </li>
          ))}
        </ol>
        <div className="px-6 py-5 max-sm:px-4" aria-live="polite">
          <h3 className="text-h2">{v.nombre}</h3>
          {grupo('Catena calcula con esto', ['cobro', 'plazo'])}
          {grupo('Anotado para consultar', ['consulta'])}
        </div>
      </div>
    </section>
  )
}

function Dato({ nombre, valor, antes }: { nombre: string; valor: string; antes?: string | null }) {
  return (
    <div className={`grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-4 py-2.5 ${antes ? 'bg-respaldo-c -mx-3 rounded-control px-3' : ''}`}>
      <dt className="text-tinta-2">{nombre}</dt>
      <dd><strong>{valor}</strong>{antes && <span className="block text-chico">Antes: {antes}</span>}</dd>
    </div>
  )
}

function Registrar({ o, alGuardar }: { o: T['Obra']; alGuardar: () => void }) {
  const accion = useAccion()
  const vigente = o.contrato.versiones.at(-1)!
  const [abierto, abrir] = useState(false)
  const [campo, ponerCampo] = useState<Campo>('termino')
  const [valor, ponerValor] = useState('')
  const [motivo, ponerMotivo] = useState('')
  const c = vigente.condiciones.find((x) => x.campo === campo)!
  const cambiarA = (n: Campo) => { ponerCampo(n); ponerValor(vigente.condiciones.find((x) => x.campo === n)!.dato) }

  return (
    <>
      <button type="button" className="boton" onClick={() => { cambiarA('termino'); ponerMotivo(''); abrir(true) }}>Anotar un cambio</button>
      <Dialogo abierto={abierto} alCambiar={abrir} titulo="Anotar un cambio del contrato" detalle="Lo de antes queda guardado. Los cobros que ya hiciste no cambian.">
        <form className="mt-5 grid gap-2.5" onSubmit={(ev) => {
          ev.preventDefault()
          accion.mutate(cambiarContrato(o, campo, valor.trim(), motivo.trim()), { onSuccess: () => { abrir(false); alGuardar() } })
        }}>
          <label htmlFor="campo">Qué cambió</label>
          <select id="campo" value={campo} onChange={(e) => cambiarA(e.target.value as Campo)}>{vigente.condiciones.map((x) => <option key={x.campo} value={x.campo}>{x.nombre}</option>)}</select>
          <label htmlFor="valor" className="mt-2">{AYUDA[campo]}</label>
          <input id="valor" required maxLength={160} type={campo === 'termino' ? 'date' : 'text'} inputMode={c.uso === 'cobro' ? 'numeric' : campo === 'multa' ? 'decimal' : undefined} value={valor} onChange={(e) => ponerValor(e.target.value)} />
          <p className="text-chico text-tinta-2">Hoy dice: {c.valor}</p>
          <label htmlFor="porque" className="mt-2">Por qué cambió</label>
          <input id="porque" required minLength={3} maxLength={200} value={motivo} onChange={(e) => ponerMotivo(e.target.value)} placeholder="La constructora entregó tarde el piso" />
          <button className="boton boton-fuerte mt-3" disabled={accion.isPending || valor.trim() === c.dato}>Guardar el cambio</button>
        </form>
      </Dialogo>
    </>
  )
}
