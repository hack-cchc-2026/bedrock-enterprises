import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { ErrorApi } from '../api'
import { hora } from '../formato'
import { Entrar } from './Entrar'

/** Espera el dato, y si se cae la conexión muestra el último que llegó y de qué hora es. */
export function Con<D>({ datos: q, children }: { datos: UseQueryResult<D, Error>; children: (d: D) => ReactNode }) {
  if (q.error instanceof ErrorApi && q.error.estado === 401) return <Entrar />
  if (q.data === undefined)
    return q.error
      ? <div role="alert" className="bg-blanco p-6"><h2>No se pudo abrir</h2><p className="mt-2">{q.error.message}</p>
          <button type="button" className="boton mt-4" onClick={() => q.refetch()}>Intentar de nuevo</button></div>
      : <p role="status" className="text-acero-2">Buscando tus datos…</p>
  return (
    <>
      {q.error && <p role="alert" className="mb-5 bg-respaldo px-4 py-3 font-semibold print:hidden">Sin conexión. Estos datos son de las {hora(q.dataUpdatedAt)}.</p>}
      {children(q.data)}
    </>
  )
}
