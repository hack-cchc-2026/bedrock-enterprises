import { ESTADO } from '../estados'
import { pesos } from '../formato'
import { Cadena } from './Cadena'

interface Montos { trabado: number; listo: number; esperando: number; pagado: number }

/** Dónde está la plata: cada monto avanza al eslabón siguiente. Es el único bloque oscuro de la pantalla. */
export function Plata({ trabado, listo, esperando, pagado }: Montos) {
  const filas = [
    { nombre: 'Terminado, falta la foto', monto: trabado, color: ESTADO.respaldo.noche, nota: trabado ? 'Falta revisar la foto o el acta' : 'Todo tiene respaldo' },
    { nombre: 'Listo para cobrar', monto: listo, color: ESTADO.listo.noche, nota: 'Con descuentos hechos, sin IVA' },
    { nombre: 'Esperando pago', monto: esperando, color: ESTADO.ejecucion.noche, nota: esperando ? 'Ya está en la constructora' : 'Nada pendiente de pago' },
    { nombre: 'Pagado', monto: pagado, color: ESTADO.reconocido.noche, nota: 'En estas obras' },
  ]
  return (
    <section aria-label="Dónde está tu plata" className="rounded-tarjeta bg-noche px-7 pt-7 pb-6 text-blanco max-sm:px-5 max-sm:py-4">
      <Cadena eslabones={filas.map((f) => ({
        clave: f.nombre, color: f.monto ? f.color : 'var(--color-noche-3)',
        contenido: (
          <div className="max-sm:grid max-sm:grid-cols-[minmax(0,1fr)_auto] max-sm:items-center max-sm:gap-x-3">
            <p className="leading-tight">{f.nombre}</p>
            <p className={`cifra mt-1.5 text-cifra max-lg:text-[28px] max-sm:mt-0 max-sm:text-[24px] ${f.monto ? '' : 'text-noche-4'}`}>{pesos(f.monto)}</p>
            <p className="mt-1 text-chico leading-snug text-noche-4 max-sm:hidden">{f.nota}</p>
          </div>
        ),
      }))} />
    </section>
  )
}
