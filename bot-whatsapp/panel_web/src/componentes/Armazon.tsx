import { useEffect } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { Toaster } from 'sonner'
import { ErrorApi, useDatos, type T } from '../api'
import { PLAZO, ESTADO } from '../estados'
import { useAvisos } from './Avisos'
import { Entrar } from './Entrar'
import { Icono, Marca, type NombreIcono } from './Icono'
import { Preguntar } from './Preguntar'

const SECCIONES: [string, NombreIcono, string][] = [['/', 'casa', 'Inicio'], ['/obras', 'obra', 'Obras'], ['/cobros', 'plata', 'Cobros'], ['/gastos', 'boleta', 'Gastos']]
const ABAJO = 'flex min-h-[64px] w-full flex-col items-center justify-center gap-1 text-chico leading-none text-acero-2'

export function Armazon() {
  const sesion = useDatos<T['Sesion']>('/sesion', 60_000)
  const inicio = useDatos<T['Inicio']>('/inicio', 10_000)
  const { pathname } = useLocation()
  useEffect(() => { scrollTo(0, 0) }, [pathname])
  const afuera = sesion.error instanceof ErrorApi && sesion.error.estado === 401
  const visita = !!sesion.data?.visita
  const avisos = useAvisos(!!sesion.data && !afuera && !visita)
  // La demo se proyecta: usa todo el ancho y deja el menú fuera.
  const proyectando = pathname === '/demo' && !afuera

  return (
    <div className={proyectando || afuera ? '' : 'sm:grid sm:grid-cols-[228px_minmax(0,1fr)] max-md:sm:grid-cols-[84px_minmax(0,1fr)] print:block'}>
      {!proyectando && !afuera && (
        <aside className="sticky top-0 flex h-dvh flex-col border-r border-linea bg-blanco px-3 py-5 max-sm:hidden max-md:px-2 print:hidden">
          <Link to="/" aria-label="Catena, inicio" className="flex min-h-[44px] items-center px-3 max-md:justify-center max-md:overflow-hidden max-md:px-0 max-md:[&>span]:w-[31px] max-md:[&>span]:overflow-hidden"><Marca /></Link>
          <nav className="mt-6 grid gap-1" aria-label="Secciones">{SECCIONES.map(([ruta, icono, nombre]) => (
            <NavLink key={ruta} to={ruta} end={ruta === '/'} className="flex min-h-[48px] items-center gap-3 rounded-[4px] px-3 text-acero-2 hover:bg-hormigon aria-[current=page]:bg-muro aria-[current=page]:font-semibold aria-[current=page]:text-acero max-md:flex-col max-md:justify-center max-md:gap-0.5 max-md:px-0 max-md:py-2 max-md:text-chico">
              <Icono n={icono} className="size-[22px]" /> {nombre}
            </NavLink>
          ))}</nav>
          {inicio.data && (
            <div className="mt-6 border-t border-linea pt-5 max-md:hidden">
              <p className="px-3 text-chico text-acero-2">Mis obras</p>
              <ul className="mt-1.5">{inicio.data.obras.map((o) => (
                <li key={o.codigo}><NavLink to={`/obras/${o.codigo}`} className="flex min-h-[44px] items-center gap-2.5 rounded-[4px] px-3 leading-tight hover:bg-hormigon aria-[current=page]:font-semibold">
                  <i className="size-2.5 flex-none" style={{ background: ESTADO[PLAZO[o.plazo].tono].color }} /><span>{o.nombre}<span className="sr-only">, {PLAZO[o.plazo].nombre}</span></span>
                </NavLink></li>
              ))}</ul>
            </div>
          )}
          <div className="mt-auto grid gap-3">
            {avisos}
            {!visita && <Preguntar className="boton w-full max-md:flex-col max-md:gap-0.5 max-md:px-0 max-md:text-chico" />}
            <p className="px-3 text-acero-2 max-md:hidden">{sesion.data?.nombre}</p>
          </div>
        </aside>
      )}
      <div className="min-w-0">
        {!proyectando && <header className="flex min-h-[60px] items-center justify-between gap-3 border-b border-linea bg-blanco px-4 sm:hidden print:hidden"><Link to="/"><Marca /></Link>{avisos}<span className="text-acero-2 max-[440px]:hidden">{sesion.data?.nombre}</span></header>}
        {visita && !proyectando && (
          <p className="flex min-h-[44px] flex-wrap items-center justify-center gap-x-2 border-b border-linea bg-blanco px-5 py-2 text-center text-chico text-acero-2 print:border-0">
            Estás mirando el panel de {sesion.data?.nombre}. Los datos de las obras son ficticios y solo el jefe puede hacer cambios.
          </p>
        )}
        {sesion.data?.demo && !visita && !proyectando && (
          <p className="flex min-h-[44px] flex-wrap items-center justify-center gap-x-2 border-b border-linea bg-blanco px-5 text-center text-chico text-acero-2 print:border-0">
            Datos ficticios de demostración. <Link to="/demo" className="inline-flex min-h-[44px] items-center font-semibold text-acero underline underline-offset-4 print:hidden">Abrir la demo</Link>
          </p>
        )}
        <main className={proyectando ? '' : 'mx-auto max-w-[1240px] px-8 pt-8 pb-20 max-md:px-6 max-sm:px-4 max-sm:pt-6 max-sm:pb-[110px] print:p-0'}>
          {afuera ? <Entrar /> : <Outlet />}
        </main>
      </div>
      {!afuera && !proyectando && (
        <nav className={`fixed inset-x-0 bottom-0 z-7 grid ${visita ? 'grid-cols-4' : 'grid-cols-5'} border-t border-losa bg-blanco sm:hidden print:hidden`} aria-label="Secciones">
          {SECCIONES.map(([ruta, icono, nombre]) => <NavLink key={ruta} to={ruta} end={ruta === '/'} className={`${ABAJO} aria-[current=page]:bg-muro aria-[current=page]:font-semibold aria-[current=page]:text-acero`}><Icono n={icono} className="size-6" /> {nombre}</NavLink>)}
          {!visita && <Preguntar className={ABAJO} />}
        </nav>
      )}
      <Toaster position="bottom-center" mobileOffset={{ bottom: 84 }} offset={{ bottom: 28 }} containerAriaLabel="Avisos" toastOptions={{
        unstyled: true,
        classNames: {
          toast: 'flex w-full items-center gap-4 rounded-[4px] bg-acero px-5 py-3 text-blanco font-texto print:hidden',
          title: 'text-cuerpo leading-snug',
          actionButton: 'ml-auto min-h-[44px] flex-none rounded-[4px] bg-blanco px-4 text-cuerpo font-semibold text-acero',
          error: 'border-l-6 border-bloqueado',
        },
      }} />
    </div>
  )
}
