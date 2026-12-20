export function Entrar() {
  const vencido = new URLSearchParams(location.search).get('enlace') === 'vencido'
  return (
    <section className="mx-auto max-w-[560px] panel mt-10 p-8 max-sm:p-5">
      <h1 className="text-[30px]">{vencido ? 'Ese enlace ya venció' : 'Entra desde tu WhatsApp'}</h1>
      <p className="mt-4">Escribe <strong>panel</strong> en el WhatsApp de Katena y te mando {vencido ? 'uno nuevo' : 'el enlace'}. No necesitas contraseña.</p>
    </section>
  )
}
