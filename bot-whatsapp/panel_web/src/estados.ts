import type { T } from './api'
import type { NombreIcono } from './componentes/Icono'

export type Estado = T['Casilla']['estado']

/** palabra, ícono, color del trazo, relleno de la palmeta y fondo claro. */
export const ESTADO: Record<Estado, { nombre: string; icono: NombreIcono; color: string; relleno: string; claro: string }> = {
  pendiente: { nombre: 'Sin empezar', icono: 'vacio', color: 'var(--color-losa)', relleno: '#fff', claro: '#fff' },
  ejecucion: { nombre: 'En ejecución', icono: 'llana', color: 'var(--color-ejecucion)', relleno: 'var(--color-ejecucion)', claro: 'var(--color-ejecucion-c)' },
  respaldo: { nombre: 'Falta respaldo', icono: 'camara', color: 'var(--color-respaldo)', relleno: 'var(--color-respaldo)', claro: 'var(--color-respaldo-c)' },
  listo: { nombre: 'Listo para cobrar', icono: 'check', color: 'var(--color-listo)', relleno: 'var(--color-listo)', claro: 'var(--color-listo-c)' },
  reconocido: { nombre: 'Ya reconocido', icono: 'timbre', color: 'var(--color-reconocido)', relleno: 'var(--color-reconocido)', claro: 'var(--color-hormigon)' },
  bloqueado: { nombre: 'No se puede trabajar', icono: 'alto', color: 'var(--color-bloqueado)', relleno: 'var(--color-bloqueado)', claro: 'var(--color-bloqueado-c)' },
}
export const palabra = (d: T['Casilla']) => ESTADO[d.estado].nombre + (d.estado === 'ejecucion' ? ` ${d.pct}%` : '')

export const PLAZO: Record<T['Obra']['plazo'], { nombre: string; icono: NombreIcono; tono: Estado }> = {
  adelantada: { nombre: 'Adelantada', icono: 'check', tono: 'listo' },
  en_plazo: { nombre: 'En plazo', icono: 'check', tono: 'listo' },
  atencion: { nombre: 'Se está atrasando', icono: 'reloj', tono: 'respaldo' },
  atrasada: { nombre: 'Atrasada', icono: 'reloj', tono: 'bloqueado' },
}

type EstadoCobro = T['Cobro']['estado']
export const COBRO: Record<EstadoCobro, { nombre: string; boton: string; tono: Estado; icono: NombreIcono }> = {
  por_preparar: { nombre: 'Por aprobar', boton: 'Aprobar este cobro', tono: 'pendiente', icono: 'vacio' },
  preparado: { nombre: 'Aprobado por ti', boton: 'Aprobar de nuevo con los datos de hoy', tono: 'ejecucion', icono: 'check' },
  presentado: { nombre: 'Presentado a la constructora', boton: 'Ya lo presenté', tono: 'ejecucion', icono: 'reloj' },
  observado: { nombre: 'Con observaciones', boton: 'Me hicieron una observación', tono: 'bloqueado', icono: 'alto' },
  aprobado: { nombre: 'Aprobado por la constructora', boton: 'La constructora lo aprobó', tono: 'listo', icono: 'check' },
  facturado: { nombre: 'Facturado', boton: 'Ya lo facturé', tono: 'listo', icono: 'boleta' },
  pagado: { nombre: 'Pagado', boton: 'Ya me pagaron', tono: 'reconocido', icono: 'timbre' },
}

export function porPiso(deptos: T['Casilla'][]): [string, string[]][] {
  const pisos = new Map<string, string[]>()
  for (const d of deptos) pisos.set(d.piso, [...(pisos.get(d.piso) ?? []), d.lote])
  return [...pisos].sort((a, b) => Number(b[0]) - Number(a[0]))
}
