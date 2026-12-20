import { useEffect, useState } from 'react'
import type { T } from '../api'

type Suceso = T['Suceso']
const RECIENTE = 90_000, COLGADO = 240_000, MARCADO = 20_000
const edad = (s: Suceso) => Date.now() - +new Date(s.creado_en)
const cerrado = (s: Suceso) => s.terminado || edad(s) > COLGADO

/**
 * Muestra lo que ya hizo Katena, a un ritmo que se alcanza a leer: los pasos y los números vienen del servidor,
 * aquí solo se decide cuándo aparecen. Si llega otro mensaje, espera a que termine el que está en pantalla.
 */
export function useReproductor(vivo: T['Vivo']) {
  const { sucesos, obras } = vivo
  const ultimo = sucesos[0]
  const [ahora, poner] = useState(() => ({ id: ultimo?.id, n: ultimo && edad(ultimo) < RECIENTE ? 0 : Infinity, marca: !!ultimo && edad(ultimo) < RECIENTE }))
  const [elegida, elegir] = useState<string>()
  const [vistos, recordar] = useState(() => sucesos.map((x) => x.id))

  const s = sucesos.find((x) => x.id === ahora.id)
  const listo = !s || (cerrado(s) && ahora.n >= s.pasos.length)
  const nuevo = sucesos.findLast((x) => !vistos.includes(x.id))

  // Antes de pintar: si no, por un instante se verían los números de después
  if (nuevo && listo) {
    recordar([...vistos, nuevo.id])
    elegir(undefined)
    poner({ id: nuevo.id, n: 0, marca: true })
  }

  const falta = !!s && ahora.n < s.pasos.length
  useEffect(() => {
    if (!falta) return
    const t = setTimeout(() => poner((a) => ({ ...a, n: a.n + 1 })), ahora.n ? 1300 : 900)
    return () => clearTimeout(t)
  }, [falta, ahora.n, ahora.id])

  useEffect(() => {
    if (!listo || !ahora.marca) return
    const t = setTimeout(() => poner((a) => ({ ...a, marca: false })), MARCADO)
    return () => clearTimeout(t)
  }, [listo, ahora.marca, ahora.id])

  const obra = obras.find((o) => o.codigo === (elegida ?? s?.obra)) ?? obras[0]
  const pasos = s ? s.pasos.slice(0, ahora.n) : []
  const cambio = !!s && (listo || pasos.some((p) => p.clave === 'calculo'))
  // Lo que vino después de este mensaje en la misma obra. Sin nada después, vale lo de ahora.
  const i = s ? sucesos.indexOf(s) : -1
  const siguiente = s && sucesos.slice(0, i).findLast((x) => x.obra === s.obra)
  const foto = !s ? undefined : !cambio ? s.edificio : siguiente?.edificio
  const por = new Map(foto?.map(([lote, estado, pct]) => [lote, { estado, pct }]))

  return {
    obra, suceso: s, pasos, listo, cambio, marcar: ahora.marca && !elegida,
    deptos: obra?.departamentos.map((d) => ({ ...d, ...por.get(d.lote) })) ?? [],
    cifras: !s || !obra ? obra?.cifras : !cambio ? s.antes : siguiente ? s.despues ?? obra.cifras : obra.cifras,
    verObra: (codigo: string) => { elegir(codigo); poner({ id: sucesos.find((x) => x.obra === codigo)?.id, n: Infinity, marca: false }) },
    repetir: (id: string) => { elegir(undefined); poner({ id, n: 0, marca: true }) },
  }
}
export type Reproductor = ReturnType<typeof useReproductor>
