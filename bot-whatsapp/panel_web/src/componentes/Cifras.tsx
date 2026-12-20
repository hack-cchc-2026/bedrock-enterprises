import { useEffect, useRef, useState } from 'react'
import type { T } from '../api'
import { fechaBreve, pesos } from '../formato'

const quieto = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** El número avanza hasta el nuevo en vez de saltar, para que se note que cambió. */
function useConteo(meta: number) {
  const [n, poner] = useState(meta)
  const desde = useRef(meta)
  useEffect(() => {
    const a = desde.current, t0 = performance.now()
    if (a === meta) return
    let cuadro = 0
    const paso = (t: number) => {
      const x = quieto() ? 1 : Math.max(0, Math.min(1, (t - t0) / 1100))
      desde.current = x === 1 ? meta : Math.round(a + (meta - a) * (1 - (1 - x) ** 4))
      poner(desde.current)
      if (x < 1) cuadro = requestAnimationFrame(paso)
    }
    cuadro = requestAnimationFrame(paso)
    return () => cancelAnimationFrame(cuadro)
  }, [meta])
  return n
}

/** `sube`: solo cuenta lo que entra. Lo que sale de «falta la foto» ya se ve sumado en «por cobrar». */
function Monto({ nombre, valor, era, sube }: { nombre: string; valor: number; era: number | null; sube?: boolean }) {
  const n = useConteo(valor), dif = era === null ? 0 : valor - era
  return <Una nombre={nombre} valor={pesos(n)} cambio={dif && !(sube && dif < 0) ? `${dif > 0 ? '+' : ''}${pesos(dif)}` : ''} bueno={dif > 0} />
}

function Una({ nombre, valor, cambio, bueno }: { nombre: string; valor: string; cambio: string; bueno: boolean }) {
  return (
    <div>
      <dt className="text-chico text-noche-4">{nombre}</dt>
      <dd className="cifra mt-0.5 text-[26px] whitespace-nowrap max-sm:text-[21px]">{valor}</dd>
      <dd className={`h-6 text-chico font-semibold whitespace-nowrap ${bueno ? 'text-[#7cf0bd]' : 'text-[#ffb3a6]'}`}>{cambio && <span key={cambio} className="entra inline-block">{cambio}</span>}</dd>
    </div>
  )
}

export const dias = (a: string, b: string) => Math.round((+new Date(b) - +new Date(a)) / 864e5)

/** Lo que cambió con el mensaje, de antes a después. */
export function Cifras({ c, antes }: { c: T['Cifras']; antes: T['Cifras'] | null }) {
  const corre = antes?.termino && c.termino ? dias(antes.termino, c.termino) : 0
  return (
    <dl className="grid grid-cols-4 gap-x-6 max-lg:gap-x-4 max-sm:grid-cols-2 max-sm:gap-y-2">
      <Monto nombre="Por cobrar" valor={c.listo} era={antes?.listo ?? null} />
      <Monto nombre="Falta la foto" valor={c.trabado} era={antes?.trabado ?? null} sube />
      {c.ganancia !== null && <Monto nombre="Ganancia" valor={c.ganancia} era={antes?.ganancia ?? null} />}
      <Una nombre="Terminan" valor={c.termino ? fechaBreve(c.termino) : 'Sin fecha'} cambio={corre ? `${Math.abs(corre)} ${Math.abs(corre) === 1 ? 'día' : 'días'} ${corre > 0 ? 'después' : 'antes'}` : ''} bueno={corre < 0} />
    </dl>
  )
}
