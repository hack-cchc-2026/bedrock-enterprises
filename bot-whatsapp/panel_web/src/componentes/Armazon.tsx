import { useEffect } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { Toaster } from 'sonner'
import { ErrorApi, useDatos, type T } from '../api'
import { Entrar } from './Entrar'
import { Icono, type NombreIcono } from './Icono'
import { Preguntar } from './Preguntar'

const SECCIONES: [string, NombreIcono, string][] = [['/', 'casa', 'Inicio'], ['/obras', 'obra', 'Obras'], ['/cobros', 'plata', 'Cobros'], ['/gastos', 'boleta', 'Gastos']]

export function Armazon() {
  const sesion = useDatos<T['Sesion']>('/sesion', 60_000)
  const { pathname } = useLocation()
  useEffect(() => { scrollTo(0, 0) }, [pathname])
  const afuera = sesion.error instanceof ErrorApi && sesion.error.estado === 401

  const menu = (arriba: boolean) => SECCIONES.map(([ruta, icono, nombre]) => (
    <NavLink key={ruta} to={ruta} end={ruta === '/'} className={arriba
      ? 'flex min-h-16 items-center gap-2 border-b-5 border-transparent px-4 font-semibold text-[#d5dce1] aria-[current=page]:border-cono aria-[current=page]:text-blanco max-md:px-2.5'
      : 'flex min-h-[66px] flex-col items-center justify-center gap-[3px] border-t-5 border-transparent text-chico font-semibold text-acero-2 aria-[current=page]:border-cono aria-[current=page]:text-acero'}>
      <Icono n={icono} className={arriba ? undefined : 'size-6'} /> {nombre}
    </NavLink>
  ))

  return (
    <>
      <header className="sticky top-0 z-5 bg-acero text-blanco print:hidden">
        <div className="mx-auto flex min-h-16 max-w-[1180px] items-center gap-7 px-5 max-md:gap-3">
          <Link to="/" className="flex min-h-[48px] items-center gap-2.5 font-titulo text-[26px] leading-none font-bold">
            <svg viewBox="0 0 22 22" className="size-[22px]" aria-hidden="true"><path fill="#fff" d="M0 0h10v10H0zM12 0h10v10H12z" /><path fill="var(--color-cono)" d="M0 12h22v10H0z" /></svg>BedRock
          </Link>
          {!afuera && <nav className="flex flex-1 gap-1 max-sm:hidden" aria-label="Secciones">{menu(true)}</nav>}
          <span className="ml-auto max-md:sm:hidden">{sesion.data?.nombre}</span>
          {!afuera && sesion.data && <Preguntar />}
        </div>
      </header>
      {sesion.data?.demo && (
        <div className="bg-respaldo-c px-5 text-center text-chico print:text-left">
          Datos ficticios de demostración. <Link to="/demo" className="inline-flex min-h-[48px] items-center font-semibold underline print:hidden">Abrir la demo</Link>
        </div>
      )}
      <main className="mx-auto max-w-[1180px] px-5 pt-8 pb-[120px] max-sm:px-4 max-sm:pt-[22px] max-sm:pb-[170px] print:p-0">
        {afuera ? <Entrar /> : <Outlet />}
      </main>
      {!afuera && <nav className="fixed inset-x-0 bottom-0 z-7 grid grid-cols-4 border-t-2 border-losa bg-blanco sm:hidden print:hidden" aria-label="Secciones">{menu(false)}</nav>}
      <Toaster position="bottom-center" mobileOffset={{ bottom: 150 }} offset={{ bottom: 32 }} containerAriaLabel="Avisos" toastOptions={{
        unstyled: true,
        classNames: {
          toast: 'flex w-full items-center gap-4 rounded-[6px] bg-acero px-5 py-3.5 text-blanco font-texto print:hidden',
          title: 'text-cuerpo leading-snug',
          actionButton: 'ml-auto min-h-[48px] flex-none rounded-[4px] bg-blanco px-4 text-cuerpo font-semibold text-acero',
          error: 'border-l-8 border-bloqueado',
        },
      }} />
    </>
  )
}
