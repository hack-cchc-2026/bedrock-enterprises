/** Texto de WhatsApp: *negrita* y enlaces, sin interpretar nada más. */
export function TextoChat({ children }: { children: string }) {
  return (
    <span className="wrap-anywhere whitespace-pre-wrap">
      {children.split(/(\*[^*\n]+\*|https?:\/\/\S+)/).map((t, i) =>
        i % 2 === 0 ? t
          : t.startsWith('*') ? <strong key={i}>{t.slice(1, -1)}</strong>
            : <a key={i} href={t} className="underline">{t.includes('/panel/entrar') ? 'Abrir el panel' : t}</a>)}
    </span>
  )
}
