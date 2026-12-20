import { useEffect } from 'react'
import { useAccion, useDatos, type Accion, type T } from '../api'
import { Con } from '../componentes/Con'
import { Escenario } from '../componentes/Escenario'
import { useReproductor } from '../componentes/reproductor'

/** Los controles son del que presenta, no del público: van en el teclado y no se ven. */
const TECLAS: Record<string, Accion> = {
  1: { ruta: '/demo/noticia/buena', callado: true },
  2: { ruta: '/demo/noticia/foto', callado: true },
  3: { ruta: '/demo/noticia/mala', callado: true },
  4: { ruta: '/demo/noticia/dudosa', callado: true },
  ArrowRight: { ruta: '/demo/dia', callado: true },
  R: { ruta: '/demo/reiniciar' }, // con mayúscula, para no borrar sin querer
}

/** Para presentar: la misma vista en vivo, a pantalla completa. Cabe en 1280 × 720. */
export function Demo() {
  return <Con datos={useDatos<T['Vivo']>('/vivo', 800)}>{(v) => <Escena vivo={v} />}</Con>
}

function Escena({ vivo }: { vivo: T['Vivo'] }) {
  const r = useReproductor(vivo)
  const { mutate, isPending } = useAccion()
  useEffect(() => {
    function tecla(e: KeyboardEvent) {
      const accion = TECLAS[e.key]
      if (!accion || isPending || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return
      e.preventDefault()
      mutate(accion)
    }
    addEventListener('keydown', tecla)
    return () => removeEventListener('keydown', tecla)
  }, [mutate, isPending])
  return <Escenario vivo={vivo} r={r} puede className="md:h-[calc(100dvh-60px)]" />
}
