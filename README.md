# Catena

Equipo **BedRock Enterprises**, Hack 2026 CChC (18 al 20 de diciembre de 2026), Track 3: cadena de valor.

## El problema

Una pyme subcontratista de cerámica termina trabajo que después no puede cobrar a tiempo. El avance queda repartido en mensajes, audios y fotos de WhatsApp. Cuando llega el corte, al dueño le faltan respaldos, no sabe cuánto puede cobrar y arriesga pasar dos veces el mismo departamento.

## La solución

Los maestros siguen escribiendo por WhatsApp como siempre. Catena ordena esos mensajes como avance por departamento y le muestra al dueño qué resolver hoy, cuánto puede cobrar y qué le falta.

- **WhatsApp.** «Terminamos el 202 y dejamos el 204 a la mitad» queda anotado en la obra. El dueño y los maestros también preguntan: «¿cómo va Los Boldos?», «¿qué falta para el corte?».
- **Panel web.** Inicio con lo que hay que resolver, la obra por pisos y departamentos, los cobros, los gastos y un botón para preguntar. El dueño corrige, revisa respaldos y aprueba.

La IA entiende los mensajes y redacta. **El código calcula** los metros, los montos y las fechas. La misma función alimenta el panel y las respuestas de WhatsApp, así que dan la misma cifra.

## Probarla en 3 comandos

Con Python 3.11 o más nuevo, en Mac o Linux. No hace falta Node, WhatsApp ni una clave de Claude.

```bash
git clone -b panel-bedrock https://github.com/hack-cchc-2026/bedrock-enterprises.git
cd bedrock-enterprises/bot-whatsapp
MODO_DEMO=1 TRANSCRIPCION=off bash iniciar.sh
```

En Windows, el último comando es:

```powershell
$env:MODO_DEMO="1"; $env:TRANSCRIPCION="off"; powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

La consola muestra un enlace de entrada. Ábrelo, anda a `/panel/demo` y aprieta **Empezar el día**: son 16 pasos, desde el primer audio de la mañana hasta el cierre. También puedes escribir tú como Luis o como Juan. Todas las personas, obras, boletas y montos son ficticios.

Sin `ANTHROPIC_API_KEY`, la demo lee los mensajes con reglas simples y responde con plantillas. La pantalla lo avisa. Con la clave usa Claude.

## Cómo funciona

```
Maestro ──WhatsApp──► Meta ──► FastAPI ──► Claude entiende el mensaje
                                  │
                                  ▼
                     obras.py calcula avance y cobro ◄──► SQLite
                                  │
                   ┌──────────────┴──────────────┐
                   ▼                             ▼
          Respuestas y avisos            Panel del dueño
             por WhatsApp             (React, en /panel)
```

| Carpeta | Qué hay |
|---|---|
| `bot-whatsapp/app/` | Entrada de WhatsApp, lectura con Claude, transcripción y motor de avance y cobro |
| `bot-whatsapp/app/panel/` | API del panel, consultas, vigía, acceso y datos de demo |
| `bot-whatsapp/panel_web/` | Pantallas. `dist/` va compilado para no instalar Node |

La configuración completa está en [`bot-whatsapp/README.md`](bot-whatsapp/README.md), con los pasos para [subirla a la nube](bot-whatsapp/README.md#subirlo-a-la-nube).

## Cinco preguntas sobre el agente

1. **¿Quién es el dueño?** El dueño de la pyme. Cada uno ve solo sus obras y responde por lo que aprueba. Los maestros nunca reciben montos.
2. **¿Cuándo actúa?** Cuando llega un mensaje, cuando alguien pregunta y cuando el vigía encuentra algo que avisar: el cierre del día, un corte que llega mañana, un departamento bloqueado o una obra que se atrasa.
3. **¿Hasta dónde llega solo?** Anota avances, frena lo repetido y prepara el cobro. No aprueba respaldos, no cobra y no le escribe a la constructora. Eso lo decide el dueño.
4. **¿Cómo se corrige?** El dueño cambia el avance desde el panel y queda en el historial. Casi todo se puede deshacer. Si un mensaje es dudoso, no cambia nada y queda para revisar.
5. **¿Qué necesita para funcionar?** Un número de WhatsApp Business, una clave de Claude, un servidor con Python y los datos del contrato: departamentos, metros, precio, anticipo y retención.

## Qué es propio y qué no

**Propio:** el motor de avance y cobro, la lectura de reportes y boletas, las consultas, el vigía, el acceso y el diseño del panel con sus palmetas.

**Herramientas de IA:** Claude (API de Anthropic) lee mensajes y boletas y redacta respuestas. Whisper transcribe audios, en Groq cuando corre en la nube. Claude Code y Codex ayudaron a programar.

**De terceros:** ECC (habilidades para agentes, en `third_party/`), FastAPI, Pydantic, SQLite, faster-whisper, React, Vite, Tailwind CSS, diálogo y avisos al estilo de shadcn/ui (Radix UI y Sonner), TanStack Query, React Router y la tipografía Barlow.
