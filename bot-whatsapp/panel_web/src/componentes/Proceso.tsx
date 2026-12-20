import type { T } from '../api'
import { aplicarMedida, revisar, useAccion } from '../api'
import { momento, pesos } from '../formato'
import { Icono, type NombreIcono } from './Icono'
import type { Reproductor } from './reproductor'

type Tono = NonNullable<T['Suceso']['tono']>
export const TONO: Record<Tono, { icono: NombreIcono; fondo: string; color: string }> = {
  buena: { icono: 'check', fondo: 'bg-listo-c', color: 'text-listo' },
  mala: { icono: 'alto', fondo: 'bg-bloqueado-c', color: 'text-bloqueado' },
  duda: { icono: 'pregunta', fondo: 'bg-respaldo-c', color: 'text-tinta' },
  freno: { icono: 'alto', fondo: 'bg-respaldo-c', color: 'text-tinta' },
}
const ICONO: Record<string, NombreIcono> = { aviso: 'campana', foto: 'camara', pregunto: 'pregunta', recomienda: 'idea', espera: 'reloj' }
/** Lo que el servidor está haciendo después del último paso que anotó. */
const HACIENDO: Record<string, string> = { '': 'Leyendo el mensaje', entendio: 'Comparándolo con la obra', reviso: 'Calculando', calculo: 'Avisando' }

/** El mensaje que llegó y lo que Katena hizo con él, paso a paso. */
export function Proceso({ r, puede }: { r: Reproductor; puede: boolean }) {
  const { suceso: s, pasos, listo } = r
  const accion = useAccion()
  if (!s) return <p className="m-auto max-w-[26ch] text-center text-tinta-2">Cuando alguien escriba por WhatsApp desde esta obra, lo ves aquí</p>
  const fin = listo && s.tono ? TONO[s.tono] : null
  const c = listo ? s.conviene : null
  // La foto se aprueba aquí mismo, mirándola
  const porAprobar = puede && listo && s.foto ? s.lotes.filter((l) => r.obra?.departamentos.some((d) => d.lote === l && d.estado === 'respaldo')) : []
  return (
    <div key={s.id} aria-live="polite">
      <div className="entra">
        <p className="flex justify-between gap-3 text-chico text-tinta-2"><strong className="text-tinta">{s.quien}</strong>{momento(s.creado_en)}</p>
        <div className="mt-2 rounded-[4px_14px_14px_14px] bg-porcelana px-4 py-3 leading-snug">
          {s.foto && <img src={s.foto} alt="Foto que llegó" className="mb-2 max-h-40 rounded-control" />}
          {s.via === 'audio' && <Icono n="audio" />} {s.texto}
        </div>
      </div>

      <ol className="mt-5">
        {pasos.map((p, i) => (
          <li key={p.clave + i} className="entra relative grid grid-cols-[24px_minmax(0,1fr)] gap-x-3 pb-4 last:pb-0">
            {(i < pasos.length - 1 || !listo) && <i className="absolute top-6 bottom-0 left-[11.5px] w-px bg-losa" />}
            <span className="grid size-6 place-items-center rounded-full bg-cobalto-c text-cobalto"><Icono n={ICONO[p.clave] ?? 'check'} className="size-3.5" /></span>
            <div className="leading-snug"><p className="font-semibold">{p.titulo}</p>{p.detalle && <p className="text-chico text-tinta-2">{p.detalle}</p>}</div>
          </li>
        ))}
        {!listo && (
          <li className="grid grid-cols-[24px_minmax(0,1fr)] items-center gap-x-3">
            <span className="pensando flex justify-center gap-[3px]" aria-hidden="true">{[0, 1, 2].map((i) => <i key={i} className="size-[5px] rounded-full bg-cobalto" />)}</span>
            <p className="text-tinta-2">{HACIENDO[pasos.at(-1)?.clave ?? ''] ?? 'Terminando'}</p>
          </li>
        )}
      </ol>

      {fin && (
        <div className={`entra mt-5 rounded-control px-4 py-3.5 ${fin.fondo}`}>
          <p className="flex items-center gap-2 font-semibold"><Icono n={fin.icono} className={`size-5 ${fin.color}`} />{s.titulo}</p>
          {s.tono === 'mala' && !!s.plata && <p className="mt-1">Si nadie hace nada, cuesta <strong>{pesos(Math.abs(s.plata))}</strong></p>}
        </div>
      )}
      {porAprobar.map((l) => (
        <button key={l} type="button" className="entra boton boton-fuerte mt-3 w-full" disabled={accion.isPending}
          onClick={() => accion.mutate({ ...revisar(s.obra, l, 'foto'), deshacer: undefined, callado: true })}>Está bien, aprobar el {l}</button>
      ))}
      {c && (
        <div className="entra mt-3 rounded-control border border-linea px-4 py-3.5">
          <p className="leading-snug font-semibold">{c.corto}</p>
          <p className="mt-1">Ganas <strong className="text-listo">{pesos(c.mejora)} más</strong></p>
          {puede && c.id !== null && <button type="button" className="boton boton-fuerte mt-3 w-full" disabled={accion.isPending} onClick={() => accion.mutate(aplicarMedida(c.id!))}>Hacer el cambio</button>}
        </div>
      )}
    </div>
  )
}
