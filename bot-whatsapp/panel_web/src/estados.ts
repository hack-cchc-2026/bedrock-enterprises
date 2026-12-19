import type { T } from './api'
import type { NombreIcono } from './componentes/Icono'

export type Estado = T['Casilla']['estado']

/** palabra, versión corta para el edificio, ícono, color, fondo claro y color sobre petróleo. */
export const ESTADO: Record<Estado, { nombre: string; corta: string; icono: NombreIcono; color: string; claro: string; noche: string }> = {
  pendiente: { nombre: 'Sin empezar', corta: 'Sin empezar', icono: 'vacio', color: 'var(--color-losa)', claro: '#fff', noche: '#4d7073' },
  ejecucion: { nombre: 'En ejecución', corta: 'En ejecución', icono: 'llana', color: 'var(--color-ejecucion)', claro: 'var(--color-ejecucion-c)', noche: '#63b3e0' },
  respaldo: { nombre: 'Falta respaldo', corta: 'Falta respaldo', icono: 'camara', color: 'var(--color-respaldo)', claro: 'var(--color-respaldo-c)', noche: '#f2b624' },
  listo: { nombre: 'Listo para cobrar', corta: 'Listo', icono: 'check', color: 'var(--color-listo)', claro: 'var(--color-listo-c)', noche: '#48bd8a' },
  reconocido: { nombre: 'Ya reconocido', corta: 'Reconocido', icono: 'timbre', color: 'var(--color-reconocido)', claro: 'var(--color-muro)', noche: '#8fa6a5' },
  bloqueado: { nombre: 'No se puede trabajar', corta: 'Bloqueado', icono: 'alto', color: 'var(--color-bloqueado)', claro: 'var(--color-bloqueado-c)', noche: '#f5826a' },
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
