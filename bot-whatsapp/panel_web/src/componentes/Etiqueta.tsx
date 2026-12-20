import { ESTADO, type Estado } from '../estados'
import { Icono, type NombreIcono } from './Icono'

/** Color, ícono y palabra, siempre juntos. */
export function Etiqueta({ tono, icono, children }: { tono: Estado; icono: NombreIcono; children: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-control px-2.5 py-1 text-chico leading-tight font-semibold whitespace-nowrap"
      style={{ background: ESTADO[tono].claro, boxShadow: tono === 'pendiente' ? 'inset 0 0 0 1px var(--color-losa)' : undefined }}>
      <Icono n={icono} /> {children}
    </span>
  )
}
