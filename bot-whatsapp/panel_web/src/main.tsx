import '@fontsource/barlow/latin-400.css'
import '@fontsource/barlow/latin-500.css'
import '@fontsource/barlow/latin-600.css'
import '@fontsource/barlow-condensed/latin-600.css'
import './index.css'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Route, Routes } from 'react-router'
import { Armazon } from './componentes/Armazon'
import { Aviso } from './pantallas/Aviso'
import { Cobro } from './pantallas/Cobro'
import { Cobros } from './pantallas/Cobros'
import { Demo } from './pantallas/Demo'
import { Gastos } from './pantallas/Gastos'
import { Inicio } from './pantallas/Inicio'
import { Obra } from './pantallas/Obra'
import { Obras } from './pantallas/Obras'

// Sin reintentos: la próxima consulta llega en 3 segundos. «always» para enterarse de que no hay conexión.
const datos = new QueryClient({
  defaultOptions: {
    queries: { retry: false, networkMode: 'always', refetchIntervalInBackground: false },
    mutations: { networkMode: 'always' },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={datos}>
      <BrowserRouter basename="/panel">
        <Routes>
          <Route path="aviso/:llave" element={<Aviso />} />
          <Route element={<Armazon />}>
            <Route index element={<Inicio />} />
            <Route path="obras" element={<Obras />} />
            <Route path="obras/:codigo" element={<Obra />} />
            <Route path="cobros" element={<Cobros />} />
            <Route path="cobros/:obra" element={<Cobro />} />
            <Route path="gastos" element={<Gastos />} />
            <Route path="demo" element={<Demo />} />
            <Route path="*" element={<><h1>Esta página no existe</h1><Link to="/" className="boton mt-5">Ir al inicio</Link></>} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
