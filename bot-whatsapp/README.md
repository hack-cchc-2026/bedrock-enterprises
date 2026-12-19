# Catena · bot de boletas por WhatsApp

Un trabajador le manda por WhatsApp una foto de su boleta (o un PDF) al número del bot. El bot la descarga, se la pasa a Claude para leer los datos (comercio, RUT, folio, fecha, total, categoría) y le contesta con un resumen. Todo queda en una base SQLite que se puede bajar como CSV.

```
Trabajador ──foto──► WhatsApp (Meta) ──POST /webhook──► este servidor ──► Claude
     ▲                                                   │  guarda en SQLite
     └──────────────── resumen por WhatsApp ◄────────────┘
```

También acepta **audios**: si el trabajador no tiene la boleta, puede dictar la compra ("compré 3 cajas de tornillos a 4.500 cada una en Sodimac"). El audio se transcribe con Whisper (Claude no escucha audio) y Claude saca los datos de ese texto. Queda registrado como `declaracion_audio`, con la transcripción guardada.

```
audio .ogg ──► Whisper (texto) ──► Claude (datos) ──► respuesta "Entendí: «…»" + resumen
```

Comandos que entiende el bot: **resumen** (total del mes), **anular** (borra la última boleta) y cualquier otro texto muestra la ayuda.

---

## Correrlo en tu computador

Necesitas Python 3.11 o más nuevo y [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/) (en Mac: `brew install cloudflared`).

### 1. Configurar el `.env`

```bash
cd bot-whatsapp
cp .env.example .env
```

Abre `.env` y completa:

| Variable | De dónde sale |
|---|---|
| `WHATSAPP_TOKEN` | Pedírselo a Cristóbal **por privado** (nunca por el repo ni por un grupo). También se genera en Meta → app Catena → WhatsApp → Paso 1. Probar → *Generar identificador*. El de prueba dura 24 h. |
| `WHATSAPP_APP_SECRET` | Meta → app Catena → Configuración de la aplicación → Información básica → Clave secreta. |
| `ANTHROPIC_API_KEY` | Pedírsela a Cristóbal por privado. |
| `WHATSAPP_VERIFY_TOKEN` | Invéntalo tú (cualquier texto largo). Lo vas a pegar igual en Meta en el paso 3. |
| `ADMIN_TOKEN` | Invéntalo tú. Sirve para bajar el CSV. |
| `TRANSCRIPCION` | `local` (Whisper en tu computador, gratis; la primera vez descarga ~480 MB), `api` (OpenAI/Groq, necesita `TRANSCRIPCION_API_KEY`) u `off`. |

El `.env` está en `.gitignore`: **no lo subas nunca**.

### 2. Levantar el bot y el túnel

En Mac o Linux, en una terminal:

```bash
bash iniciar.sh          # crea el entorno virtual la primera vez y levanta el bot en :8000
```

En otra terminal:

```bash
bash tunel.sh            # te da una URL https://algo.trycloudflare.com
```

Prueba en el navegador `https://TU-URL.trycloudflare.com/`: tiene que mostrar `{"ok":true}`.

#### En Windows

Instala [Python](https://www.python.org/downloads/) (marca **"Add python.exe to PATH"** en el instalador). Después, en PowerShell dentro de `bot-whatsapp`:

```powershell
copy .env.example .env
notepad .env
```

Ojo: al guardar en el Bloc de notas elige **"Todos los archivos"**, para que no quede como `.env.txt`.

En una ventana de PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

En otra ventana:

```powershell
powershell -ExecutionPolicy Bypass -File .\tunel.ps1
```

La primera vez, `tunel.ps1` instala `cloudflared` con `winget`. Después hay que cerrar la ventana y correrlo de nuevo.

Whisper (los audios) funciona igual en Windows. Si al arrancar aparece un error de DLL de `ctranslate2`, instala el [Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe) y vuelve a correr `iniciar.ps1`.

### 3. Apuntar el webhook de Meta a tu túnel

Meta manda los mensajes a **una sola URL** a la vez. Si el bot estaba corriendo en otro computador, ahora va a apuntar al tuyo.

1. Meta for Developers → app **Catena** → Casos de uso → WhatsApp → **Paso 2. Configuración de producción → Configurar Webhooks**.
2. **URL de devolución de llamada:** `https://TU-URL.trycloudflare.com/webhook`
3. **Identificador de verificación:** el mismo `WHATSAPP_VERIFY_TOKEN` de tu `.env`.
4. **Verificar y guardar.** En la terminal del bot debería aparecer `GET /webhook?hub.mode=subscribe... 200 OK`.

Cada vez que reinicies `tunel.sh` la URL cambia y hay que repetir este paso.

### 4. Agregar tu celular como destinatario

El número de prueba (+1 555 656 5213) solo puede conversar con hasta 5 números registrados. En Meta → WhatsApp → **Paso 1. Probar** → Destinatario → *Administrar lista de números* → agrega tu celular y escribe el código que te llega por WhatsApp.

### 5. Probar

Manda "hola" al **+1 555 656 5213** y después una foto de una boleta.

---

## Si algo no funciona

| Síntoma | Causa probable | Solución |
|---|---|---|
| No aparece ningún `POST /webhook` en la terminal | La cuenta de WhatsApp no está suscrita a la app, o el webhook apunta a otra URL | Revisa el paso 3. Si la URL está bien, corre el comando de abajo. |
| `POST /webhook ... 401` | `WHATSAPP_APP_SECRET` incorrecto | Cópialo de nuevo desde Meta. |
| `Error enviando mensaje ... (#190)` | Token vencido o mal pegado | Genera uno nuevo y reinicia el bot. |
| `(#131030) Recipient phone number not in allowed list` | Tu celular no está en la lista de destinatarios | Paso 4. |
| Responde "Por ahora no puedo escuchar audios" | Whisper no está instalado o `TRANSCRIPCION=off` | Reinicia con `bash iniciar.sh` (instala lo que falte) y revisa el `.env`. |
| El primer audio se demora mucho | Se está descargando el modelo de Whisper | Espera; en la terminal aparece `Modelo Whisper listo`. |
| El bot responde "Tuve un problema leyendo el archivo" | Error al llamar a Claude | Mira el `ERROR` en la terminal (key inválida, sin créditos, etc.). |

Suscribir la cuenta de WhatsApp Business a la app (lee el token desde tu `.env`, sin mostrarlo):

```bash
TOKEN=$(grep '^WHATSAPP_TOKEN=' .env | cut -d= -f2-)
curl -s -X POST "https://graph.facebook.com/v26.0/1723033582675871/subscribed_apps" -H "Authorization: Bearer $TOKEN"; echo
```

Debe responder `{"success":true}`.

Después de cambiar el `.env`, reinicia el bot (Ctrl + C y `bash iniciar.sh`): solo lee el `.env` al arrancar.

---

## Estructura

```
app/
  main.py        servidor FastAPI: /webhook (GET verificación, POST mensajes) y /export.csv
  whatsapp.py    WhatsApp Cloud API: bajar fotos, mandar mensajes, verificar la firma de Meta
  extractor.py   Claude: foto/PDF o texto dictado → datos de la compra (herramienta registrar_boleta)
  transcriptor.py  Whisper: audio de WhatsApp → texto (local con faster-whisper o vía API)
  db.py          SQLite: guardar boletas, resumen del mes, anular
  mensajes.py    textos que recibe el trabajador
  config.py      lee el .env
tests/           pruebas con WhatsApp y Claude simulados (no necesitan internet)
```

Correr las pruebas:

```bash
.venv/bin/pip install pytest jsonschema
.venv/bin/python -m pytest -q
```

Bajar todas las boletas como CSV: `https://TU-URL/export.csv?token=TU_ADMIN_TOKEN`.

## Notas

- El bot guarda las fotos en `archivos/` y los datos en `boletas.db`. Las dos cosas están en `.gitignore` porque tienen datos personales de las boletas.
- Política de privacidad publicada: https://crist0balsoto.github.io/catena-privacidad/
- Para que no dependa de un computador prendido hay que subirlo a un servidor (Railway, Cloudflare Workers, etc.) y usar un token permanente de un usuario del sistema de Meta Business.
