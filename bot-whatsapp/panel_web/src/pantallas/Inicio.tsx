import { useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { Conviene } from '../componentes/Conviene'
import { Escenario } from '../componentes/Escenario'
import { MisObras } from '../componentes/FilaObra'
import { PorResolver } from '../componentes/PorResolver'
import { useReproductor } from '../componentes/reproductor'

export function Inicio() {
  const sesion = useDatos<T['Sesion']>('/sesion', 60_000)
  const inicio = useDatos<T['Inicio']>('/inicio', 5000)
  return (
    <>
      <Con datos={useDatos<T['Vivo']>('/vivo', 1000)}>{(v) => <EnVivo vivo={v} puede={sesion.data?.visita === false} />}</Con>
      {inicio.data && (
        <div className="pagina grid gap-6">
          <div className="grid grid-cols-2 items-start gap-6 max-md:grid-cols-1">
            <PorResolver tareas={inicio.data.tareas} />
            <Conviene />
          </div>
          <MisObras obras={inicio.data.obras} titulo="Mis obras" />
        </div>
      )}
    </>
  )
}

function EnVivo({ vivo, puede }: { vivo: T['Vivo']; puede: boolean }) {
  const r = useReproductor(vivo)
  return <Escenario vivo={vivo} r={r} puede={puede} className="md:h-[clamp(540px,calc(100dvh-104px),860px)]" />
}
