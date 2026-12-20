const ZONA = 'America/Santiago'
const numero = (n: number, dec: number) => n.toLocaleString('es-CL', { maximumFractionDigits: dec, useGrouping: 'always' })

export const pesos = (n: number) => (n < 0 ? '−$' : '$') + numero(Math.abs(n), 0)
export const metros = (n: number) => numero(n, 2) + ' m²'
export const pct = (n: number) => numero(n, 0) + '%'
export const pila = (nombre: string) => nombre.split(' ')[0] ?? nombre
export const plural = (n: number, uno: string, varios: string) => `${n} ${n === 1 ? uno : varios}`

const hoyISO = () => new Date().toLocaleDateString('en-CA', { timeZone: ZONA })
const mediodia = (iso: string) => new Date(iso + 'T12:00:00Z')
export const diasHasta = (iso: string) => Math.round((+mediodia(iso) - +mediodia(hoyISO())) / 864e5)

/** Una fecha como se habla: «mañana», «el jueves», «el 3 de enero». */
export function dia(iso: string): string {
  const n = diasHasta(iso)
  const cerca: Record<string, string> = { '-1': 'ayer', 0: 'hoy', 1: 'mañana', 2: 'pasado mañana' }
  if (cerca[n]) return cerca[n]
  const f = mediodia(iso)
  if (n > 2 && n < 7) return 'el ' + f.toLocaleDateString('es-CL', { weekday: 'long', timeZone: 'UTC' })
  return 'el ' + f.toLocaleDateString('es-CL', { day: 'numeric', month: 'long', timeZone: 'UTC' })
}
/** «3 de enero» */
export const fechaCorta = (iso: string) => mediodia(iso).toLocaleDateString('es-CL', { day: 'numeric', month: 'long', timeZone: 'UTC' })
/** «3 de enero de 2027»: en un contrato la fecha va completa. */
export const fechaLarga = (iso: string) => mediodia(iso).toLocaleDateString('es-CL', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })
export const corteHablado = (iso: string) => (diasHasta(iso) < 0 ? `El corte fue ${dia(iso)}` : `El corte es ${dia(iso)}`)
export const terminoHablado = (iso: string) => (diasHasta(iso) < 0 ? `Debía terminar ${dia(iso)}` : `Termina ${dia(iso)}`)

export const hora = (cuando: string | number) =>
  new Date(cuando).toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: ZONA })

/** Un momento pasado: «recién», «hace 5 minutos», «hoy a las 16:05», «ayer a las 9:10». */
export function momento(iso: string): string {
  const min = Math.floor((Date.now() - +new Date(iso)) / 6e4)
  if (min < 1) return 'recién'
  if (min < 60) return `hace ${plural(min, 'minuto', 'minutos')}`
  const fecha = new Date(iso).toLocaleDateString('en-CA', { timeZone: ZONA })
  return diasHasta(fecha) >= -1 ? `${dia(fecha)} a las ${hora(iso)}` : dia(fecha)
}

export function saludo(): string {
  const h = Number(hora(Date.now()).slice(0, 2))
  return h < 12 ? 'Buenos días' : h < 20 ? 'Buenas tardes' : 'Buenas noches'
}

/** «Sábado 19 de diciembre» */
export function hoyHablado(iso: string): string {
  const t = mediodia(iso).toLocaleDateString('es-CL', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).replace(',', '')
  return t.charAt(0).toUpperCase() + t.slice(1)
}
