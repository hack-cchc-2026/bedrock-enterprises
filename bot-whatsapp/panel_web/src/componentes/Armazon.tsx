import { useEffect } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { Toaster } from 'sonner'
import { ErrorApi, useDatos, type T } from '../api'
import { useAvisos } from './Avisos'
import { AvisoVivo } from './AvisoVivo'
import { Entrar } from './Entrar'
import { Icono, Marca, type NombreIcono } from './Icono'

const SECCIONES: [string, NombreIcono, string][] = [['/', 'casa', 'En vivo'], ['/obras', 'obra', 'Obras'], ['/cobros', 'plata', 'Cobros'], ['/gastos', 'boleta', 'Gastos']]

export function Armazon() {
  const sesion = useDatos<T['Sesion']>('/sesion', 60_000)
  const { pathname } = useLocation()
  useEffect(() => { scrollTo(0, 0) }, [pathname])
  const afuera = sesion.error instanceof ErrorApi && sesion.error.estado === 401
  const visita = !!sesion.data?.visita, conDemo = !!sesion.data?.demo && !visita
  const avisos = useAvisos(!!sesion.data && !afuera && !visita)
  // En vivo y la demo usan toda la pantalla
  const completa = !afuera && (pathname === '/' || pathname === '/demo')

  return (
    <>
      <header className="sticky top-0 z-6 flex h-15 items-center gap-8 border-b border-linea bg-blanco px-8 max-md:gap-4 max-md:px-6 max-sm:static max-sm:px-4 print:hidden">
        <Link to="/" aria-label="Catena, inicio"><Marca /></Link>
        {!afuera && (
          <nav className="flex gap-1 max-sm:hidden" aria-label="Secciones">
            {SECCIONES.map(([ruta, , nombre]) => <NavLink key={ruta} to={ruta} end={ruta === '/'} className="flex min-h-10 items-center rounded-control px-3.5 font-medium text-tinta-2 transition-colors hover:text-tinta aria-[current=page]:bg-cobalto-c aria-[current=page]:text-cobalto">{nombre}</NavLink>)}
          </nav>
        )}
        {sesion.data && !afuera && (
          <div className="ml-auto flex items-center gap-2 text-chico text-tinta-2">
            {visita ? <span>Datos ficticios, solo lectura</span> : sesion.data.demo && <span className="max-md:hidden">Datos ficticios</span>}
            {conDemo && <NavLink to="/demo" className="flex min-h-10 items-center rounded-control px-3 font-semibold text-tinta hover:bg-porcelana aria-[current=page]:text-cobalto">Demo</NavLink>}
            {avisos}
            <span className="max-sm:hidden">{sesion.data.nombre}</span>
          </div>
        )}
      </header>
      <main className={completa ? '' : 'pagina'}>{afuera ? <Entrar /> : <Outlet />}</main>
      {!afuera && !completa && sesion.data && <AvisoVivo />}
      {!afuera && (
        <nav className="fixed inset-x-0 bottom-0 z-7 grid grid-cols-4 border-t border-linea bg-blanco sm:hidden print:hidden" aria-label="Secciones">
          {SECCIONES.map(([ruta, icono, nombre]) => <NavLink key={ruta} to={ruta} end={ruta === '/'} className="flex min-h-[60px] flex-col items-center justify-center gap-1 text-chico leading-none text-tinta-2 aria-[current=page]:font-semibold aria-[current=page]:text-cobalto"><Icono n={icono} className="size-[22px]" /> {nombre}</NavLink>)}
        </nav>
      )}
      <Toaster position="bottom-center" mobileOffset={{ bottom: 76 }} offset={{ bottom: 28 }} containerAriaLabel="Avisos" toastOptions={{
        unstyled: true,
        classNames: {
          toast: 'flex w-full items-center gap-4 rounded-tarjeta bg-tinta px-5 py-3 text-blanco font-texto print:hidden',
          title: 'text-cuerpo leading-snug',
          actionButton: 'ml-auto min-h-[40px] flex-none rounded-control bg-blanco px-4 text-cuerpo font-semibold text-tinta',
          error: 'bg-bloqueado',
        },
      }} />
    </>
  )
}
