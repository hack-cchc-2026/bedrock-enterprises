import { useAccion, useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Escenario } from '../componentes/Escenario'
import { useReproductor } from '../componentes/reproductor'

/** Para presentar: la misma vista en vivo, con botones que mandan un mensaje del maestro. Cabe en 1280 × 720. */
export function Demo() {
  return <Con datos={useDatos<T['Vivo']>('/vivo', 800)}>{(v) => <Escena vivo={v} />}</Con>
}

function Escena({ vivo }: { vivo: T['Vivo'] }) {
  const r = useReproductor(vivo)
  return <Escenario vivo={vivo} r={r} puede className="md:h-[calc(100dvh-60px)]"><Controles /></Escenario>
}

const BOTON = 'min-h-10 rounded-control bg-porcelana text-chico font-semibold transition-colors hover:bg-cobalto-c hover:text-cobalto'

function Controles() {
  const accion = useAccion()
  const dia = useDatos<T['Dia']>('/demo/dia', 3000)
  const hacer = (ruta: string) => accion.mutate({ ruta, callado: true })
  const siguiente = dia.data?.siguiente
  return (
    <div className="border-t border-linea p-3">
      <div className="grid grid-cols-4 gap-2" role="group" aria-label="Mandar un mensaje de ejemplo">
        {(['buena', 'mala', 'dudosa'] as const).map((n) => <button key={n} type="button" className={`${BOTON} first-letter:uppercase`} disabled={accion.isPending} onClick={() => hacer(`/demo/noticia/${n}`)}>{n}</button>)}
        <button type="button" className={BOTON} disabled={accion.isPending} onClick={() => hacer('/demo/reiniciar')}>Reiniciar</button>
      </div>
      {siguiente && <button type="button" className="mt-1 min-h-9 w-full text-chico text-tinta-2 hover:text-tinta" disabled={accion.isPending} onClick={() => hacer('/demo/dia')}>Día completo, paso {siguiente.n} de {dia.data!.total}</button>}
    </div>
  )
}
