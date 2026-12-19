import type { T } from '../api'
import { metros, pesos } from '../formato'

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
    <section className="my-6 border-l-8 border-respaldo bg-respaldo-c p-[22px] print:hidden">
      <h2>BedRock frenó {frenados.length === 1 ? 'un cobro repetido' : `${frenados.length} cobros repetidos`}</h2>
      <ul className="mt-2 grid gap-3">{frenados.map((f, i) => (
        <li key={i}>El <strong>{f.lote}</strong> ya se cobró en un corte anterior. Eran <strong>{pesos(f.bruto)}</strong> en bruto.
          <span className="block text-chico">«{f.mensaje.texto}», {f.mensaje.quien}</span></li>
      ))}</ul>
    </section>
  )
}
