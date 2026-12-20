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
- Para que no dependa de un computador prendido, sigue [Subirlo a la nube](#subirlo-a-la-nube).

## Piloto de terreno · Parque Los Boldos

Un maestro envía texto libre al mismo número de WhatsApp. El bot registra el original,
interpreta avances acumulados por departamento con Claude y envía al responsable un
resumen con incidencia, pendientes y monto estimado. El maestro no tiene que llenar un
formulario. El avance puede llegar escrito, dictado o como foto:

| Llega | Qué hace el bot |
|---|---|
| Texto o audio de avance | Lo anota, avisa al responsable y le confirma al maestro lo anotado, sin montos |
| Foto con «202 terminado» | La guarda como evidencia del 202. No valida el respaldo: la revisa el responsable |
| Foto sin comentario | La lee como boleta. Si no lo es, pregunta de qué departamento es |
| «corrijo: el 204 va en 40%» | Baja el avance si ese dato lo informó el mismo maestro y nadie revisó el respaldo |
| «¿Cómo va el 204?» | Responde. No se registra como avance |
| «Me equivoqué, era el 204» | Devuelve el anterior a como estaba y anota el correcto, con las mismas condiciones |
| «Compré adhesivo por 40 lucas» | Registra el gasto declarado, escrito o dictado |
| «Mañana terminamos el 203», «gracias jefe» | Conversa. No cambia ningún dato |
| Algo que no se entiende o no calza | Pregunta una sola cosa, y lee la respuesta junto con lo anterior |
| Boleta o compra dictada que nombra la obra | La asocia a esa obra. Avisa si RUT y folio ya estaban |

Los teléfonos que no están en ninguna obra siguen usando solo la rendición de gastos.

### Probar el recorrido sin credenciales ni envíos

Desde `bot-whatsapp/`, con las dependencias instaladas según las instrucciones anteriores:

```bash
.venv/bin/python -m pytest -q -s tests/test_terreno.py::test_corte_boldos
```

El ensayo usa un webhook firmado, SQLite temporal y respuestas simuladas de Meta y
Claude. El mensaje «Obra Los Boldos, terminamos el 202 y dejamos el 204 a la mitad.
Falta adhesivo» suma 55 m² físicos. Un segundo mensaje con el mismo porcentaje suma cero.

| Paso | Instalado acumulado | Presentable del corte | Neto estimado |
|---|---:|---:|---:|
| Datos iniciales | 223,52 m² | 74,76 m² | $420.525 |
| Llega el reporte | 278,52 m² | 74,76 m² | $420.525 |
| Responsable revisa el 202 | 278,52 m² | 110,76 m² | $623.025 |
| Término y revisión del 204 | 297,52 m² | 148,76 m² | $836.775 |

El ejemplo es ficticio. Se excluyen los 148,76 m² ya reconocidos. El precio es
$7.500/m² sin IVA, con devolución de anticipo del 20% limitada al saldo y retención
del 5% sobre el bruto. El cálculo usa centésimas de m² y redondeo al peso.
Solo se incluyen lotes completos con respaldo revisado. El saldo es una estimación
para preparar el corte, no un pago recibido ni un documento enviado a la constructora.

### Consultar desde el computador

```bash
export DB_PATH="$(mktemp -d)/piloto.db"
.venv/bin/python -m app.bitacora importar ejemplos/boldos.json
.venv/bin/python -m app.bitacora resumen boldos
.venv/bin/python -m app.bitacora pendientes
```

Usar la misma base para el servidor y la CLI. La importación crea **un corte por
obra** y rechaza reimportaciones del mismo código. El resumen JSON incluye el
desglose por lote y los últimos 20 reportes de terreno, con hora UTC, texto original,
lectura estructurada, motivo de revisión e incremento de m². La tabla `reportes`
conserva el historial completo y el teléfono. Los nombres mencionados en texto no
acreditan asistencia ni jornadas. Restringir el acceso al archivo SQLite y a las
salidas de consola porque contienen datos privados.

### Piloto con teléfonos de prueba

1. Copiar el JSON fuera del repositorio y sustituir los números ficticios por los del
   piloto en formato internacional sin signo +. Definir responsables autorizados
   para consultar los montos. Dar de alta cada obra con código único en minúsculas.
2. Configurar las credenciales de Meta y Claude, un modelo disponible en la cuenta,
   `WHATSAPP_APP_SECRET` y `WHATSAPP_PHONE_NUMBER_ID`. Incluir ambos roles en
   `NUMEROS_PERMITIDOS`. Sin secreto la ruta de terreno queda desactivada.
   Importar el JSON privado en una base nueva y arrancar el bot. Antes del ensayo
   el responsable debe iniciar conversación para abrir la ventana de servicio de Meta.
3. El maestro envía su mensaje. Si figura en dos obras se necesita un código inequívoco
   como «boldos, terminamos el 202». Sin identificación, se retiene el reporte sin
   reenviarlo y se le pregunta al maestro de qué obra es. Un administrador puede comprobarlo con `pendientes` y ejecutar
   `.venv/bin/python -m app.bitacora procesar ID_MENSAJE boldos` una vez aclarada
   la obra. Esto vuelve a invocar a Claude, sin mandar WhatsApp. También recupera
   pendientes tras una caída o un fallo del modelo. Solo se aceptan obras asignadas.
4. El responsable consulta `obra` o `obra boldos`. Después de revisar el respaldo
   por su cuenta envía `validar boldos 202 acta-17`. Se guarda la referencia y la
   hora de revisión. El bot no inspecciona el acta ni certifica calidad.
5. Los comandos de boletas `resumen` y `anular` se reconocen como mensajes completos.
   Revisar la configuración de privacidad y consentimiento antes de operar con personas reales.

El sistema conserva el parte antes de responder HTTP 200. Un mensaje con retroceso,
lote desconocido, previo o repetido queda para revisión sin modificar ninguno de
sus lotes. Los avisos son de mejor esfuerzo y no hay reenvío automático fuera de
la ventana de WhatsApp. Consultar `obra` para recuperar el estado actual. Las
correcciones del maestro tienen los límites de la tabla de arriba; el responsable
corrige el resto en el panel. La apertura del siguiente corte queda fuera del piloto.

## Panel del dueño

El panel está en `/panel` y lo sirve este mismo servidor, con las pantallas ya compiladas en `panel_web/dist`.

### Avisos web

Entra como responsable en una ventana normal por HTTPS o localhost. Pulsa **Activar avisos** y concede permiso al navegador. En iPhone y iPad, primero agrega el panel a la pantalla de inicio y ábrelo desde ahí. Usa **Desactivar avisos** antes de compartir el dispositivo. La suscripción sigue vigente aunque venza la sesión. Para consultar los detalles necesitas una sesión válida.

Cada mensaje de WhatsApp genera como máximo un aviso por dispositivo. Tienen prioridad las incidencias, seguidas de los cambios de avance, las fotos de respaldo y los gastos válidos. Al tocar el aviso se abre la obra o la sección de gastos. Para probarlo en la demo, activa los avisos como Juan y envía un avance desde el chat de Luis en otra pestaña.

El servidor genera las claves VAPID y guarda las suscripciones en SQLite. Conserva el volumen y protege las copias de seguridad. Configura `VAPID_SUBJECT` con un contacto como `mailto:soporte@tu-dominio.cl` o usa la URL HTTPS del panel que se obtiene de `PANEL_URL` o Railway. Los avisos caducan tras una hora en el proveedor. Los errores de envío se registran sin interrumpir WhatsApp.


### Demo

```bash
MODO_DEMO=1 bash iniciar.sh
```

La primera vez carga tres obras ficticias. En la consola aparece un enlace de entrada que dura 30 minutos, y `/panel/demo` simula los mensajes del equipo. Los mensajes pasan por `terreno.encolar` y `procesar_mensaje`, igual que los reales. Usa otra base si ya tienes datos: `DB_PATH=demo.db`.

Para sumar teléfonos reales a las obras de ejemplo:

```bash
.venv/bin/python -m app.panel.sembrar --jefe 569XXXXXXXX --maestro 569XXXXXXXX
```

Volver a correrlo, o apretar «Reiniciar demo», borra solo las obras de ejemplo y los datos de teléfonos `000`.

### Plan de contingencia para la demo

1. **Falla WhatsApp o la IA:** `/panel/demo` recorre los 16 pasos con el mismo código y sin internet.
2. **Falla la nube:** `MODO_DEMO=1 bash iniciar.sh` en un computador. No necesita claves.
3. **Falla todo:** tener a mano la grabación.

Antes de presentar, abrir `/conexion?token=TU_ADMIN_TOKEN`: dice si Claude tiene saldo, si el token de WhatsApp vence y cuándo llegó el último mensaje. Reiniciar la demo desde `/panel/demo` (`Mayús` + `R`) deja las obras de ejemplo como al partir.

### Simular un día de obra

`/panel/demo` se maneja con el teclado, para que en la pantalla solo se vea la obra:

| Tecla | Qué hace |
|---|---|
| `1` | Noticia buena |
| `2` | Foto del 202, para aprobarla en la pantalla |
| `3` | Noticia mala |
| `4` | Mensaje dudoso |
| `→` | Paso siguiente del día completo (16 pasos) |
| `Mayús` + `R` | Reinicia las obras de ejemplo |

Si la IA no responde se usa la lectura escrita en `app/panel/demo.py`. Todo cabe en una pantalla de 1280 × 720.

También se puede desde otra terminal, con la misma base:

```bash
.venv/bin/python -m app.panel.simular            # Enter avanza al paso siguiente
.venv/bin/python -m app.panel.simular --auto 6   # avanza solo cada 6 segundos
```

Son 16 pasos, de las 8:10 a las 18:00: audio, avance, boleta, boleta repetida, cobro frenado, mensaje dudoso, fotos, revisión, aprobación y cierre. Cada mensaje pasa por el mismo código que uno real. Con clave los textos y las boletas los lee Claude; sin ella se usa la lectura escrita en el guion. El audio trae su texto escrito, porque no hay una grabación.

- `app/panel/demo_dia.json`: el guion del día.
- `app/panel/demo_historia.json`: lo que pasó antes (27 mensajes, 12 boletas, respaldos y cobros).
- `app/panel/demo_fotos/`: baños y boletas ficticios, marcados en la imagen.

### Con obras reales

1. Importa la obra con `app.bitacora importar`, como en el piloto.
2. Agrega sus fechas: `.venv/bin/python -m app.panel.ficha CODIGO --inicio 2026-12-01 --termino 2027-01-15 --corte 2026-12-30 --constructora "Nombre" --descripcion "Cerámica de baños"`. Sin esta ficha la obra no aparece en el panel.
3. Define `PANEL_URL` con la URL del túnel, sin `/` al final. El dueño escribe **panel** por WhatsApp y recibe su enlace.
4. Con `VIGIA=1`, los avisos también salen por WhatsApp si la persona escribió en las últimas 24 horas. Con 0 quedan solo en el panel.

### Cambiar las pantallas

Hace falta Node 22 o más nuevo. Con el servidor en el puerto 8000:

```bash
cd panel_web
npm install
npm run dev      # http://localhost:5173/panel/
npm run tipos    # regenera src/tipos.ts desde la API
npm run build    # actualiza dist, que sí se sube al repo
```

### Ganchos para la entrada de WhatsApp

`await panel.guardar_evidencia(telefono, msg_id, archivo, texto)` recibe una foto de avance ya guardada, ubica la obra y el departamento, y devuelve la respuesta para el maestro. No valida el respaldo. `await panel.responder(telefono, texto)` contesta una consulta, o devuelve `None` si el teléfono no tiene obra.

## Subirlo a la nube

Un solo servicio en [Railway](https://railway.com) corre el bot, la API y el panel. Usa el `Dockerfile` y el `railway.json` de la raíz del repo. Los audios los transcribe [Groq](https://console.groq.com), porque Whisper local necesita más memoria.

1. **Proyecto.** New Project → Deploy from GitHub repo → `bedrock-enterprises`. En Settings → Source elige la rama. Si Railway no puede ver el repo de la organización: `npm i -g @railway/cli`, `railway login`, `railway init` y `railway up`, desde la raíz.
2. **Volumen.** Clic derecho en el proyecto → Volume → conéctalo al servicio con la ruta `/data`. Ahí quedan la base y las fotos. Sin volumen se borran en cada publicación.
3. **Dominio.** Settings → Networking → Generate Domain. El panel queda en `https://TU-DOMINIO/panel`.
4. **Variables.** Pega estas con sus valores. Los teléfonos van como 569XXXXXXXX.

   ```
   WHATSAPP_TOKEN=
   WHATSAPP_APP_SECRET=
   WHATSAPP_VERIFY_TOKEN=
   WHATSAPP_PHONE_NUMBER_ID=1596087426910687
   ANTHROPIC_API_KEY=
   TRANSCRIPCION_API_KEY=
   ADMIN_TOKEN=
   MODO_DEMO=1
   DEMO_JEFE=
   DEMO_MAESTRO=
   DEMO_EQUIPO=Ana:569XXXXXXXX:jefe,Luis:569XXXXXXXX:boldos,Eva:569XXXXXXXX:aromos
   VIGIA=1
   ```

5. **Webhook.** En Meta, igual que en el paso 3 de arriba, pero con `https://TU-DOMINIO/webhook`. Es uno solo: los computadores dejan de recibir mensajes.
6. **Revisar.** `https://TU-DOMINIO/conexion?token=TU_ADMIN_TOKEN` muestra qué está conectado y qué falta, sin mostrar claves.

**Token que no vence.** El de la pantalla *Probar* dura 24 horas. Para uno permanente: business.facebook.com → Configuración del negocio → Usuarios del sistema → Agregar (administrador) → Asignar activos: la app **Catena** y la cuenta de WhatsApp, con control total → Generar token → app Catena, caducidad **Nunca**, permisos `whatsapp_business_messaging` y `whatsapp_business_management`.

**Un solo servidor a la vez.** La base es SQLite: no subas el número de réplicas.

**Durante la demo.** Con `DEMO_JEFE` puesto, los pasos de `/panel/demo` también le mandan sus avisos a ese teléfono.
