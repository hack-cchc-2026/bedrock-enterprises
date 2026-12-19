import { useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { MisObras } from '../componentes/FilaObra'
import { PorResolver } from '../componentes/PorResolver'
import { TextoChat } from '../componentes/TextoChat'
import { momento, pesos, pila, plural, saludo } from '../formato'

export function Inicio() {
  return (
    <Con datos={useDatos<T['Inicio']>('/inicio')}>
      {(i) => (
        <>
          <h1>{saludo()}, {pila(i.dueno)}. {i.tareas.length ? `Tienes ${plural(i.tareas.length, 'cosa', 'cosas')} por resolver.` : 'No tienes nada por resolver.'}</h1>
          <div className="mt-7 grid grid-cols-[minmax(0,1fr)_340px] items-start gap-10 max-md:grid-cols-1 max-md:gap-6">
            <PorResolver tareas={i.tareas} />
            <aside aria-label="Tu plata" className="grid gap-5 bg-acero p-6 text-blanco max-md:order-first max-md:grid-cols-2 max-md:gap-4 max-md:p-[18px]">
              <div>
                <p>Listo para cobrar</p>
                <p className="cifra my-1 text-cifra max-md:text-trabada">{pesos(i.listo)}</p>
                <p className="text-chico text-[#c3cdd4] max-md:hidden">Trabajo terminado y con respaldo. Ya descuenta anticipo y retención, sin IVA.</p>
              </div>
              <div className="border-t border-[#44535f] pt-5 max-md:border-0 max-md:pt-0">
                <p>Terminado, sin respaldo</p>
                <p className="cifra my-1 text-trabada text-respaldo">{pesos(i.trabado)}</p>
                <p className="text-chico text-[#c3cdd4] max-md:hidden">{i.trabado ? 'No se puede cobrar hasta tener la foto o el acta.' : 'Todo lo terminado tiene respaldo.'}</p>
              </div>
              <div className={`border-t border-[#44535f] pt-5 max-md:col-span-2 max-md:pt-3 ${i.esperando_pago ? '' : 'max-md:hidden'}`}>
                <p>Esperando pago</p>
                <p className="cifra my-1 text-trabada">{pesos(i.esperando_pago)}</p>
                <p className="text-chico text-[#c3cdd4] max-md:hidden">{i.esperando_pago ? 'Cobros aprobados que todavía no te pagan.' : 'No hay cobros esperando pago.'}</p>
              </div>
            </aside>
          </div>
          <section className="mt-11">
            <h2>Mis obras</h2>
            <MisObras obras={i.obras} />
          </section>
          {i.avisos.length > 0 && (
            <section className="mt-11">
              <h2 className="mb-3.5">Lo que te avisó BedRock</h2>
              <ul className="grid gap-2.5">{i.avisos.map((a) => (
                <li key={a.id} className="bg-blanco px-[22px] py-4"><TextoChat>{a.texto}</TextoChat><p className="mt-1 text-chico text-acero-2">{momento(a.creado_en)}</p></li>
              ))}</ul>
            </section>
          )}
        </>
      )}
    </Con>
  )
}
