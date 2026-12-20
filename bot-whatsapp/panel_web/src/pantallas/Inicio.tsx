import { useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Conviene } from '../componentes/Conviene'
import { MisObras } from '../componentes/FilaObra'
import { Mensajes } from '../componentes/Mensajes'
import { Plata } from '../componentes/Plata'
import { PorResolver } from '../componentes/PorResolver'
import { TextoChat } from '../componentes/TextoChat'
import { hoyHablado, momento, pila, plural, saludo } from '../formato'

export function Inicio() {
  return (
    <Con datos={useDatos<T['Inicio']>('/inicio')}>
      {(i) => (
        <>
          <h1>{saludo()}, {pila(i.dueno)}</h1>
          <p className="mt-1.5 mb-6 text-acero-2">{hoyHablado(i.hoy)}. {i.tareas.length ? `Tienes ${plural(i.tareas.length, 'cosa', 'cosas')} por resolver.` : 'No tienes nada por resolver.'}</p>
          <Plata trabado={i.trabado} listo={i.listo} esperando={i.esperando_pago} pagado={i.pagado} />
          <Conviene />
          <div className="mt-6 grid grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)] items-start gap-6 max-lg:grid-cols-1">
            <PorResolver tareas={i.tareas} />
            <section className="panel">
              <h2 className="px-6 pt-5 pb-3 max-sm:px-4">Lo último por WhatsApp</h2>
              <Mensajes filas={i.actividad} primeros={2} />
            </section>
          </div>
          <div className="mt-6"><MisObras obras={i.obras} titulo="Mis obras" /></div>
          {i.avisos.length > 0 && (
            <section className="panel mt-6">
              <h2 className="px-6 pt-5 pb-3 max-sm:px-4">Lo que te avisó Catena</h2>
              <ul className="divide-y divide-linea border-t border-linea">{i.avisos.map((a) => (
                <li key={a.id} className="px-6 py-4 max-sm:px-4"><TextoChat>{a.texto}</TextoChat><p className="mt-1 text-chico text-acero-2">{momento(a.creado_en)}</p></li>
              ))}</ul>
            </section>
          )}
        </>
      )}
    </Con>
  )
}
