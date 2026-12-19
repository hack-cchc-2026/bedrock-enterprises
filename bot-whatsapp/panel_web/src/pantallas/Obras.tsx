import { useDatos, type T } from '../api'
import { Con } from '../componentes/Con'
import { MisObras } from '../componentes/FilaObra'

export function Obras() {
  return <Con datos={useDatos<T['Inicio']>('/inicio')}>{(i) => <><h1 className="mb-6">Mis obras</h1><MisObras obras={i.obras} /></>}</Con>
}
