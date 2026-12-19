import type { T } from '../api'
import { metros, pesos } from '../formato'
import { Icono } from './Icono'

export function Cuenta({ c }: { c: T['Cobro'] }) {
  return (
    <table className="cuenta mt-3">
      <tbody>
        <tr><td>Trabajo listo, {metros(c.m2)} a {pesos(c.precio_m2)}</td><td>{pesos(c.bruto)}</td></tr>
        <tr><td>Descuento del anticipo que ya recibiste</td><td>{pesos(-c.devolucion)}</td></tr>
        <tr><td>Retención del {c.retencion_pct}%, queda guardada hasta el final</td><td>{pesos(-c.retencion)}</td></tr>
        <tr className="total"><td>{c.estado === 'pagado' ? 'Recibiste' : 'Recibirías'}, sin IVA</td><td>{pesos(c.neto)}</td></tr>
      </tbody>
    </table>
  )
}

export function Frenados({ frenados }: { frenados: T['Frenado'][] }) {
  if (!frenados.length) return null
  return (
    <section className="my-6 flex gap-4 border border-respaldo bg-respaldo-c px-6 py-5 print:hidden max-sm:px-4">
      <Icono n="alto" className="mt-0.5 size-6" />
      <div><h2 className="text-h3">Catena frenó {frenados.length === 1 ? 'un cobro repetido' : `${frenados.length} cobros repetidos`}</h2>
      <ul className="mt-1 grid gap-2">{frenados.map((f, i) => (
        <li key={i}>El <strong>{f.lote}</strong> ya se cobró en un corte anterior. Eran <strong>{pesos(f.bruto)}</strong> en bruto.
          <span className="block text-chico">«{f.mensaje.texto}», {f.mensaje.quien}</span></li>
      ))}</ul></div>
    </section>
  )
}
