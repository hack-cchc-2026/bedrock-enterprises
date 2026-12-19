export function Entrar() {
  const vencido = new URLSearchParams(location.search).get('enlace') === 'vencido'
  return (
    <section className="mx-auto max-w-[560px] bg-blanco p-6">
      <h1>{vencido ? 'Ese enlace ya venció' : 'Entra desde tu WhatsApp'}</h1>
      <p className="mt-4">Escribe <strong>panel</strong> en el WhatsApp de BedRock y te mando {vencido ? 'uno nuevo' : 'el enlace'}. No necesitas contraseña.</p>
    </section>
  )
}
