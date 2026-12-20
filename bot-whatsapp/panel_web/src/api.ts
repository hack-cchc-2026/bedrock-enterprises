import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import type { components } from './tipos'

export type T = components['schemas']

export class ErrorApi extends Error {
  estado: number
  constructor(estado: number, mensaje: string) {
    super(mensaje)
    this.estado = estado
  }
}

const SIN_CONEXION = 'No hay conexión. Revisa internet e intenta de nuevo.'

/* El servidor manda ETag y «no-cache»: el navegador agrega If-None-Match por su cuenta
   y, con un 304, entrega el dato anterior. */
async function pedir<R>(ruta: string, opciones?: RequestInit): Promise<R> {
  let r: Response
  try {
    r = await fetch('/panel/api' + ruta, opciones)
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') throw e
    throw new ErrorApi(0, SIN_CONEXION)
  }
  if (r.ok) return r.json()
  const detalle: unknown = await r.json().then((c) => c.detail, () => null)
  throw new ErrorApi(r.status, typeof detalle === 'string' ? detalle : r.status >= 500 ? SIN_CONEXION : 'No se pudo guardar. Revisa los datos e intenta de nuevo.')
}

export function enviar<R = T['Hecho']>(ruta: string, cuerpo?: unknown): Promise<R> {
  const crudo = cuerpo instanceof Blob
  return pedir<R>(ruta, {
    method: 'POST',
    headers: { 'X-Panel': '1', 'Content-Type': crudo ? cuerpo.type : 'application/json' },
    body: crudo ? cuerpo : JSON.stringify(cuerpo ?? {}),
  })
}

export function useDatos<R>(ruta: string, cada = 3000) {
  return useQuery<R, Error>({
    queryKey: [ruta],
    queryFn: ({ signal }) => pedir<R>(ruta, { signal }),
    refetchInterval: cada,
  })
}

export interface Accion {
  ruta: string
  cuerpo?: unknown
  /** Lo que se ve de inmediato. Si el servidor rechaza, vuelve atrás. */
  antes?: (qc: QueryClient) => void
  deshacer?: Accion
  /** No hace falta decir «listo»: el resultado se ve en la pantalla. */
  callado?: boolean
}

export function useAccion() {
  const qc = useQueryClient()
  const mutacion = useMutation({
    mutationFn: (a: Accion) => enviar(a.ruta, a.cuerpo),
    onMutate: async (a) => {
      await qc.cancelQueries()
      const previo = qc.getQueriesData({})
      a.antes?.(qc)
      return previo
    },
    onSuccess: (r, a) => {
      const { deshacer, callado } = a
      if (!callado) toast(r.mensaje, deshacer && { duration: 8000, action: { label: 'Deshacer', onClick: () => mutacion.mutate(deshacer) } })
    },
    onError: (e, _a, previo) => {
      previo?.forEach(([clave, dato]) => qc.setQueryData(clave, dato))
      toast.error(e.message)
    },
    onSettled: () => qc.invalidateQueries(),
  })
  return mutacion
}

// --- Cambios inmediatos. Solo estados: los montos los calcula el servidor. ---
const cambiar = <R,>(qc: QueryClient, ruta: string, f: (d: R) => R) =>
  qc.setQueryData<R>([ruta], (d) => (d ? f(d) : d))

type Depto = T['Departamento']
const porAvance = (pct: number) => (pct === 100 ? 'respaldo' : pct ? 'ejecucion' : 'pendiente')

function enDepto(obra: string, lote: string, f: (d: Depto) => Partial<Depto>) {
  return (qc: QueryClient) =>
    cambiar<T['Obra']>(qc, `/obras/${obra}`, (o) => ({
      ...o,
      departamentos: o.departamentos.map((d) => (d.lote === lote ? { ...d, ...f(d) } : d)),
    }))
}
const rutaDepto = (obra: string, lote: string) => `/obras/${obra}/departamentos/${lote}`

type TipoRespaldo = T['RespaldoEntrada']['tipo']
export const TIPOS_RESPALDO: TipoRespaldo[] = ['foto', 'acta', 'libro de obra', 'en terreno']

function ponerRespaldo(obra: string, lote: string, tipo: TipoRespaldo, referencia = ''): Accion {
  return {
    ruta: rutaDepto(obra, lote) + '/respaldo',
    cuerpo: { tipo, referencia, quitar: false },
    antes: enDepto(obra, lote, () => ({ estado: 'listo', respaldo: { referencia: referencia || tipo, revisado_en: new Date().toISOString() } })),
  }
}
function sacarRespaldo(obra: string, lote: string): Accion {
  return {
    ruta: rutaDepto(obra, lote) + '/respaldo',
    cuerpo: { tipo: 'foto', referencia: '', quitar: true },
    antes: enDepto(obra, lote, () => ({ estado: 'respaldo', respaldo: null })),
  }
}
export const revisar = (obra: string, lote: string, tipo: TipoRespaldo, referencia = ''): Accion =>
  ({ ...ponerRespaldo(obra, lote, tipo, referencia), deshacer: sacarRespaldo(obra, lote) })

export function quitarRespaldo(obra: string, d: Depto): Accion {
  const ref = d.respaldo?.referencia ?? ''
  const tipo = TIPOS_RESPALDO.find((t) => ref.toLowerCase().startsWith(t)) ?? 'foto'
  const resto = ref.toLowerCase().startsWith(tipo) ? ref.slice(tipo.length).replace(/^[\s:·,.-]+/, '') : ref
  return { ...sacarRespaldo(obra, d.lote), deshacer: ponerRespaldo(obra, d.lote, tipo, resto || (tipo === 'foto' ? '' : 'sin número')) }
}

const ponerAvance = (obra: string, lote: string, porcentaje: number): Accion => ({
  ruta: rutaDepto(obra, lote) + '/corregir',
  cuerpo: { porcentaje },
  antes: enDepto(obra, lote, (d) => ({ pct: porcentaje, estado: d.estado === 'bloqueado' && porcentaje < 100 ? 'bloqueado' : porAvance(porcentaje) })),
})
export const corregir = (obra: string, d: Depto, pct: number): Accion =>
  ({ ...ponerAvance(obra, d.lote, pct), deshacer: ponerAvance(obra, d.lote, d.pct) })

const ponerBloqueo = (obra: string, lote: string, bloqueado: boolean, motivo: string): Accion => ({
  ruta: rutaDepto(obra, lote) + '/bloquear',
  cuerpo: { bloqueado, motivo },
  antes: enDepto(obra, lote, (d) => ({ estado: bloqueado ? 'bloqueado' : porAvance(d.pct), motivo: bloqueado ? motivo || null : null })),
})
export const bloquear = (obra: string, d: Depto, bloqueado: boolean, motivo = ''): Accion =>
  ({ ...ponerBloqueo(obra, d.lote, bloqueado, motivo), deshacer: ponerBloqueo(obra, d.lote, !bloqueado, d.motivo ?? '') })

export const pedirFoto = (obra: string, lote: string): Accion => ({ ruta: rutaDepto(obra, lote) + '/pedir-foto' })
export const subirFoto = (obra: string, lote: string, foto: File): Accion => ({ ruta: rutaDepto(obra, lote) + '/foto', cuerpo: foto })

export const resolver = (id: number, obra?: string | null): Accion => ({
  ruta: `/problemas/${id}/resolver`,
  cuerpo: { resuelto: true },
  antes: (qc) => {
    cambiar<T['Inicio']>(qc, '/inicio', (i) => ({ ...i, tareas: i.tareas.filter((t) => t.accion.problema !== id) }))
    if (obra) cambiar<T['Obra']>(qc, `/obras/${obra}`, (o) => ({ ...o, problemas: o.problemas.filter((p) => p.id !== id) }))
  },
  deshacer: { ruta: `/problemas/${id}/resolver`, cuerpo: { resuelto: false } },
})

type Pago = Pick<T['Integrante'], 'm2_dia' | 'costo' | 'pago'>
const ponerRendimiento = (obra: string, persona: string, { m2_dia, costo, pago }: Pago): Accion => ({ ruta: `/obras/${obra}/cuadrilla/${persona}`, cuerpo: { m2_dia, costo, pago } })
export const esperar = (obra: string, p: T['Integrante'], nuevo: Pago): Accion =>
  ({ ...ponerRendimiento(obra, p.id, nuevo), deshacer: ponerRendimiento(obra, p.id, p) })

export const simular = (obra: string, d: T['ImprevistoEntrada']) => enviar<T['Simulacion']>(`/obras/${obra}/simular`, d)
export const anotarImprevisto = (obra: string, d: T['ImprevistoEntrada']): Accion => ({ ruta: `/obras/${obra}/imprevistos`, cuerpo: d })
export const quitarImprevisto = (obra: string, id: string): Accion => ({ ruta: `/obras/${obra}/imprevistos/${id}/quitar` })
export const enAviso = (llave: string, que: 'aplicar' | 'anular'): Accion => ({ ruta: `/avisos/${llave}/${que}` })
export const aplicarMedida = (id: number): Accion => ({ ruta: `/recomendaciones/${id}/aplicar` })
export const ajustar = (o: T['Obra'], p: T['Parametros']): Accion =>
  ({ ruta: `/obras/${o.codigo}/parametros`, cuerpo: p, deshacer: { ruta: `/obras/${o.codigo}/parametros`, cuerpo: o.estimacion.parametros } })

export const cambiarContrato = (o: T['Obra'], campo: T['Condicion']['campo'], valor: string, motivo: string): Accion => ({
  ruta: `/obras/${o.codigo}/contrato`,
  cuerpo: { campo, valor, motivo },
  deshacer: { ruta: `/obras/${o.codigo}/contrato/${o.contrato.versiones.at(-1)!.numero + 1}/deshacer` },
})

const ponerObra = (id: number, obra: string | null): Accion => ({
  ruta: `/gastos/${id}/obra`,
  cuerpo: { obra },
  antes: (qc) => cambiar<T['Gastos']>(qc, '/gastos', (g) => ({ ...g, boletas: g.boletas.map((b) => (b.id === id ? { ...b, obra } : b)) })),
})
export const asignarGasto = (b: T['Boleta'], obra: string | null): Accion =>
  ({ ...ponerObra(b.id, obra), deshacer: ponerObra(b.id, b.obra) })

export const descartarRepetida = (id: number): Accion => ({
  ruta: `/gastos/${id}/anular`,
  cuerpo: { anular: true },
  antes: (qc) => cambiar<T['Gastos']>(qc, '/gastos', (g) => ({ ...g, boletas: g.boletas.filter((b) => b.id !== id) })),
  deshacer: { ruta: `/gastos/${id}/anular`, cuerpo: { anular: false } },
})

export function marcarCobro(c: T['Cobro'], estado: T['Cobro']['estado'], nota = '', lote: string | null = null): Accion {
  const pasar = (a: T['Cobro']['estado']) => (qc: QueryClient) => cambiar<T['Cobro']>(qc, `/cobros/${c.obra}`, (x) => ({ ...x, estado: a, siguientes: [] }))
  return {
    ruta: `/cobros/${c.id}/estado`,
    cuerpo: { estado, nota, lote, deshacer: false },
    antes: pasar(estado),
    deshacer: { ruta: `/cobros/${c.id}/estado`, cuerpo: { estado: c.estado, nota: '', lote: null, deshacer: true }, antes: pasar(c.estado) },
  }
}
export const aprobar = (c: T['Cobro']): Accion => ({ ruta: `/cobros/${c.obra}/aprobar`, cuerpo: { neto: c.neto } })

export const pasarAnterior = (c: T['CobroAnterior'], estado: T['Cobro']['estado']): Accion => ({
  ruta: `/cobros/${c.id}/estado`,
  cuerpo: { estado, nota: '', lote: null, deshacer: false },
  antes: (qc) => cambiar<T['Cobros']>(qc, '/cobros', (x) => ({ ...x, anteriores: x.anteriores.map((a) => (a.id === c.id ? { ...a, estado } : a)) })),
  deshacer: { ruta: `/cobros/${c.id}/estado`, cuerpo: { estado: c.estado, nota: '', lote: null, deshacer: true } },
})
