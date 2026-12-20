self.addEventListener('push', (evento) => {
  const { titulo, ruta } = evento.data.json()
  evento.waitUntil(self.registration.showNotification('Katena · ' + titulo, {
    body: 'Abre el panel para ver los detalles.',
    icon: '/panel/palmeta.svg',
    data: ruta,
  }))
})

self.addEventListener('notificationclick', (evento) => {
  evento.notification.close()
  evento.waitUntil(abrir(evento.notification.data))
})

async function abrir(ruta) {
  const url = new URL(ruta, self.location.origin)
  if (url.origin !== self.location.origin || !url.pathname.startsWith('/panel/')) return
  const ventanas = await self.clients.matchAll({ type: 'window', includeUncontrolled: true })
  const abierta = ventanas.find((v) => v.url === url.href)
  if (abierta) return abierta.focus()
  return self.clients.openWindow(url.href)
}
