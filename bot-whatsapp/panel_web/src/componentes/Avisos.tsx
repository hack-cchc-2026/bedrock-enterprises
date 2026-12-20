import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { enviar } from '../api'
import { Icono } from './Icono'

const compatible = window.isSecureContext && 'serviceWorker' in navigator &&
  'PushManager' in window && 'Notification' in window

async function gestor() {
  await navigator.serviceWorker.register('/panel/push.js')
  return (await navigator.serviceWorker.ready).pushManager
}

async function suscribir(clave: string) {
  const push = await gestor()
  const previa = await push.getSubscription()
  if (previa) await previa.unsubscribe()
  return push.subscribe({ userVisibleOnly: true, applicationServerKey: clave })
}

async function conPlazo<T>(tarea: Promise<T>) {
  let reloj: number | undefined
  const plazo = new Promise<never>((_, rechazar) => {
    reloj = window.setTimeout(() => rechazar(new DOMException('Sin respuesta', 'TimeoutError')), 30000)
  })
  try {
    return await Promise.race([tarea, plazo])
  } finally {
    window.clearTimeout(reloj)
  }
}

export function useAvisos(conSesion: boolean) {
  const [activo, cambiar] = useState(false)
  const [ocupado, esperar] = useState(true)

  useEffect(() => {
    if (!conSesion || !compatible) return
    let vigente = true
    async function revisar() {
      const registro = await navigator.serviceWorker.getRegistration('/panel/')
      const sub = await registro?.pushManager.getSubscription()
      const estado = sub && await enviar<{ activo: boolean }>('/push/estado', { endpoint: sub.endpoint })
      if (vigente) cambiar(!!estado?.activo)
    }
    revisar().catch(() => {
      if (vigente) toast.error('No se pudo comprobar el estado de los avisos.')
    }).finally(() => { if (vigente) esperar(false) })
    return () => { vigente = false }
  }, [conSesion])

  async function alternar() {
    esperar(true)
    try {
      if (activo) {
        const sub = await (await gestor()).getSubscription()
        if (sub) {
          await enviar('/push/desactivar', { endpoint: sub.endpoint })
          await sub.unsubscribe()
        }
        cambiar(false)
        toast('Avisos desactivados en este navegador.')
        return
      }
      if (await Notification.requestPermission() !== 'granted') {
        toast('Permite las notificaciones en los ajustes del sitio para recibir avisos.')
        return
      }
      const respuesta = await fetch('/panel/api/push/clave')
      if (!respuesta.ok) throw new Error()
      const { clave } = await respuesta.json()
      const sub = await conPlazo(suscribir(clave))
      await enviar('/push/activar', sub)
      cambiar(true)
      toast('Recibirás avisos de incidencias, avances, fotos y gastos.')
    } catch (error) {
      if (error instanceof DOMException && error.name === 'TimeoutError') {
        toast.error('El servicio de notificaciones no respondió. Vuelve a intentar.')
        return
      }
      if (error instanceof DOMException && ['AbortError', 'NotAllowedError'].includes(error.name)) {
        toast.error('Usa una ventana normal y permite los avisos en los ajustes del navegador.')
        return
      }
      toast.error('No se pudieron actualizar los avisos. Revisa tu conexión y vuelve a intentar.')
    } finally {
      esperar(false)
    }
  }

  if (!compatible || !conSesion) return null
  const texto = activo ? 'Desactivar avisos' : 'Activar avisos'
  return (
    <button type="button" onClick={alternar} disabled={ocupado} aria-pressed={activo} title={texto}
      className="flex min-h-[44px] items-center justify-center gap-2 rounded-[4px] px-2 text-chico font-semibold hover:bg-hormigon aria-pressed:bg-muro disabled:opacity-50">
      <Icono n="campana" className="size-5" />
      <span className="sm:max-md:sr-only">{texto}</span>
    </button>
  )
}
