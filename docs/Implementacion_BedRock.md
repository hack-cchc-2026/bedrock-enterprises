Sí. Estuve revisando cómo podríamos implementar BedRock técnicamente, considerando que estamos en una hackatón, que queremos una solución 100% agéntica y que toda la interacción ocurra mediante WhatsApp.

**Mi recomendación es construir un agente con memoria persistente, herramientas especializadas y capacidad de actuar autónomamente ante eventos.**

La buena noticia es que podemos construirlo con tecnologías existentes, sin entrenar modelos propios.

# 1. Stack tecnológico que utilizaría

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| WhatsApp | Twilio Sandbox / Meta Cloud API | Comunicación con trabajadores y dueño |
| Backend | Python + FastAPI | Orquestación y lógica de negocio |
| Inteligencia artificial | OpenAI Responses API | Razonamiento y selección de herramientas |
| Agentes | OpenAI Agents SDK, opcional | Orquestación y trazabilidad |
| Transcripción | GPT-4o Transcribe | Procesamiento de notas de voz |
| Visión | Modelo multimodal | Interpretación de fotografías |
| Base de datos | Supabase PostgreSQL | Memoria estructurada |
| Archivos | Supabase Storage | Contratos, fotografías y evidencias |
| Documentos | PyMuPDF + openpyxl | Procesamiento de PDF y Excel |
| Automatizaciones | APScheduler / Supabase Cron | Activaciones proactivas |
| Frontend | Next.js + Tailwind + shadcn/ui | Panel visual |
| Tiempo real | Supabase Realtime | Actualización automática del tablero |
| Despliegue | Railway + Vercel | Backend y frontend |

Para el MVP, incluso podemos prescindir del Agents SDK y utilizar directamente las herramientas de la Responses API.

# 2. Arquitectura técnica propuesta

```mermaid
flowchart TB
    subgraph Usuarios
        U1["👷 Maestro"]
        U2["👨‍💼 Dueño"]
        U3["🏗️ Capataz"]
    end

    U1 <--> WA
    U2 <--> WA
    U3 <--> WA

    WA["WhatsApp API"] <--> WEB["Webhook FastAPI"]

    WEB --> PROC["Procesador de mensajes"]

    PROC --> AUDIO["Transcripción de audio"]
    PROC --> IMG["Visión artificial"]
    PROC --> DOC["Procesamiento documental"]
    PROC --> TXT["Texto"]

    AUDIO --> AG
    IMG --> AG
    DOC --> AG
    TXT --> AG

    AG["🧠 Agente BedRock"]

    AG <--> CTX["Constructor de contexto"]
    AG <--> TOOLS["Herramientas de negocio"]

    CTX <--> DB[("Supabase PostgreSQL")]
    TOOLS <--> DB

    CRON["Eventos programados"] --> AG

    DB --> UI["Dashboard en tiempo real"]
    AG --> WA

    STORAGE["Storage"] <--> TOOLS
```

La clave es que el modelo tenga acceso a funciones que le permitan **hacer cosas reales dentro del sistema**.

# 3. Cómo implementaríamos el agente

## Function Calling

OpenAI permite entregar al modelo una colección de herramientas que puede seleccionar dependiendo de la conversación y el contexto.

Por ejemplo, podríamos implementar estas funciones.

### Herramientas de conocimiento

```python
get_company_profile()
get_user_context(phone_number)
get_active_projects()
get_project_context(project_id)
get_contract_rules(project_id)
get_worker_assignments(worker_id)
get_historical_performance()
```

### Herramientas operacionales

```python
register_progress()
register_incident()
attach_evidence()
create_task()
complete_task()
get_available_workfronts()
propose_worker_assignment()
update_project_schedule()
```

### Herramientas financieras

```python
calculate_project_margin()
calculate_daily_cost()
calculate_cashflow()
calculate_delay_cost()
generate_payment_statement()
validate_payment_statement()
get_pending_payments()
```

### Herramientas de comunicación

```python
request_missing_information()
send_worker_reminder()
notify_owner()
generate_daily_summary()
generate_project_map()
request_approval()
```

Las herramientas ejecutarían código real, consultarían la base de datos y devolverían resultados al agente.

El agente decidiría cuáles utilizar.

## Ejemplo real de razonamiento y ejecución observable

El maestro envía:

> «Terminamos el 202, pero el 204 sigue sin impermeabilizar».

El agente podría ejecutar esta secuencia de herramientas.

```text
1. get_user_context()
   → Carlos, maestro, cuadrilla 1.

2. get_worker_assignments()
   → Parque Los Boldos, piso 2.

3. get_project_context()
   → Departamento 202 = 36 m².
   → Departamento 204 = 38 m².

4. register_progress()
   → 202 terminado, pendiente de respaldo.

5. register_incident()
   → 204 bloqueado por impermeabilización.

6. get_available_workfronts()
   → Buscar otros sectores disponibles.

7. create_task()
   → Solicitar evidencia del 202.

8. calculate_delay_cost()
   → Estimar impacto de la espera registrada.

9. notify_owner()
   → Informar bloqueo y proponer alternativas.
```

Todo nace de un único mensaje de WhatsApp.

Eso es lo que construiría como núcleo agéntico.

# 4. WhatsApp: cómo integrarlo

Tenemos tres opciones principales.

| Alternativa | Dificultad | Ventaja | Desventaja |
|---|---|---|---|
| **Twilio Sandbox** | Baja | Ideal para probar rápidamente | Participantes deben unirse al entorno de pruebas |
| Meta WhatsApp Cloud API | Media | Integración oficial directa | Configuración de Meta y requisitos de producción |
| Evolution API | Media | Flexibilidad de experimentación | Algunas modalidades dependen de conexiones no oficiales |

**Para la hackatón comenzaría con Twilio Sandbox**, siempre que tengan acceso a su entorno de pruebas. La documentación actual indica que el Sandbox tradicional se configura desde la consola antigua y ofrece una alternativa de prueba para cuentas nuevas.

### Cómo funciona

1. Creamos el entorno de WhatsApp.
2. Registramos los teléfonos del equipo.
3. Configuramos una URL pública de nuestro backend.
4. Cada mensaje recibido llega a nuestro webhook.
5. El backend identifica al usuario.
6. El agente procesa el contenido.
7. Respondemos mediante la API de WhatsApp.

Ejemplo simplificado del webhook:

```python
@app.post("/webhooks/whatsapp")
async def receive_message(request: Request):
    data = await request.form()

    sender = data.get("From")
    message = data.get("Body")
    media = data.get("MediaUrl0")

    await enqueue_message(
        message_id=data["MessageSid"],
        sender=sender,
        text=message,
        media=media,
    )

    return Response(
        content="<Response/>",
        media_type="application/xml",
    )
```

En la implementación completa validaríamos la firma de Twilio, evitaríamos mensajes duplicados y procesaríamos los archivos en segundo plano.

### Importante para nuestra idea proactiva

WhatsApp tiene una ventana de atención de 24 horas desde el último mensaje del usuario. Fuera de esa ventana, los mensajes iniciados por la empresa requieren plantillas aprobadas.

Por eso, durante la hackatón haría que todos los participantes inicien una conversación con BedRock antes de la demostración.

Para producción prepararíamos plantillas para los recordatorios y notificaciones permitidos.

[Documentación oficial de Twilio WhatsApp Sandbox](https://www.twilio.com/docs/whatsapp/sandbox)

# 5. Cómo implementaríamos la memoria del agente

Acá hay una decisión arquitectónica que considero fundamental.

**La fuente de verdad de BedRock debe ser PostgreSQL.**

El modelo recibe el contexto relevante para cada interacción y las herramientas consultan la información actualizada.

## Modelo de datos propuesto

```mermaid
erDiagram
    COMPANIES ||--o{ USERS : tiene
    COMPANIES ||--o{ PROJECTS : administra
    PROJECTS ||--o{ CONTRACTS : contiene
    PROJECTS ||--o{ WORK_UNITS : divide
    PROJECTS ||--o{ TASKS : organiza
    PROJECTS ||--o{ INCIDENTS : registra
    PROJECTS ||--o{ PAYMENTS : cobra

    WORK_UNITS ||--o{ PROGRESS : registra
    PROGRESS ||--o{ EVIDENCE : respalda

    USERS ||--o{ MESSAGES : envia
    USERS ||--o{ TASKS : ejecuta

    PAYMENTS ||--o{ PAYMENT_ITEMS : incluye
    WORK_UNITS ||--o{ PAYMENT_ITEMS : contabiliza
```

### Tablas principales

| Tabla | Información |
|---|---|
| `companies` | Datos de la pyme |
| `users` | Teléfono, nombre y rol |
| `projects` | Obras activas |
| `contracts` | Condiciones contractuales |
| `work_units` | Departamentos, recintos y m² |
| `assignments` | Asignaciones de trabajadores |
| `progress` | Avances reportados |
| `evidence` | Fotos y respaldos |
| `incidents` | Interferencias y bloqueos |
| `tasks` | Checklist dinámico |
| `payments` | Estados de pago |
| `payment_items` | Detalle de cantidades reconocidas |
| `expenses` | Costos y gastos |
| `messages` | Historial de conversaciones |
| `agent_actions` | Acciones realizadas por el agente |

## Ejemplo de memoria contextual

Cuando Carlos escriba, el sistema podría construir automáticamente este contexto.

```json
{
  "user": {
    "name": "Carlos",
    "role": "worker",
    "specialty": "ceramica"
  },
  "project": {
    "name": "Parque Los Boldos",
    "current_floor": 2,
    "payment_cutoff": "tomorrow"
  },
  "assignments": [
    {
      "unit": "202",
      "area_m2": 36,
      "status": "in_progress"
    },
    {
      "unit": "204",
      "area_m2": 38,
      "status": "blocked"
    }
  ],
  "pending_tasks": [
    "Enviar evidencia de calidad del 202"
  ]
}
```

Con esto Carlos podría mandar un audio diciendo:

> «Ya terminé y aquí están las fotos».

El agente tendría contexto para preguntarle si se refiere al 202 y registrar la evidencia tras su confirmación.

Además, Carlos tendría acceso únicamente a información operacional. El dueño tendría acceso a márgenes, costos, caja y contratos según sus permisos.

# 6. Cómo hacemos que sea realmente proactivo

Este es el componente que más me interesa para la hackatón.

Normalmente los agentes se activan cuando reciben un mensaje. Nosotros implementaríamos también un **motor de eventos**.

```mermaid
flowchart LR
    A["Evento"] --> B["Consultar contexto"]
    B --> C["Evaluar situación"]
    C --> D["Seleccionar herramienta"]
    D --> E["Ejecutar acción"]
    E --> F["Verificar resultado"]
    F --> G["Actualizar memoria"]
```

## Eventos que activarían al agente

| Evento | Decisión autónoma |
|---|---|
| Son las 07:00 | Preparar planificación diaria |
| Son las 17:00 y falta reporte | Solicitar avance |
| Se registra un bloqueo | Buscar trabajo alternativo |
| Se completa un recinto | Revisar evidencia requerida |
| Faltan 48 horas para el corte | Auditar pendientes |
| Se recibe una fotografía | Asociarla al trabajo correspondiente |
| El avance queda bajo el plan | Investigar causas |
| Se acerca el pago de sueldos | Revisar disponibilidad de caja |
| Se aproxima un vencimiento | Generar recordatorio |
| Se aprueba un estado de pago | Preparar siguiente acción de cobranza |

Podemos implementarlo con tareas programadas en Python.

```python
@scheduler.scheduled_job("cron", hour=17)
async def check_daily_reports():
    projects = await get_active_projects()

    for project in projects:
        await trigger_agent(
            event="daily_report_check",
            project_id=project.id
        )
```

Cada evento pasaría por las mismas herramientas y políticas del agente.

Para la demo podríamos tener un botón interno que permita simular el paso del tiempo y activar estos eventos en vivo.

# 7. ¿Necesitamos múltiples agentes?

He considerado tres arquitecturas.

| Arquitectura | Complejidad | Control | Conveniencia para el MVP |
|---|---|---|---|
| Agente único con herramientas | Baja | Alto | ⭐⭐⭐⭐⭐ |
| Agente coordinador con especialistas | Media | Alto | ⭐⭐⭐⭐ |
| Red de agentes autónomos | Alta | Más difícil | ⭐⭐ |

Para nosotros utilizaría inicialmente un **agente coordinador con herramientas agrupadas por especialidad**.

```text
BedRock Agent
│
├── Contract Tools
│   ├── read_contract
│   ├── extract_conditions
│   └── validate_requirements
│
├── Planning Tools
│   ├── calculate_capacity
│   ├── generate_schedule
│   └── generate_checklist
│
├── Operations Tools
│   ├── register_progress
│   ├── register_incident
│   └── find_available_work
│
├── Financial Tools
│   ├── calculate_cost
│   ├── project_cashflow
│   └── generate_payment
│
└── Communication Tools
    ├── notify_owner
    ├── request_evidence
    └── request_approval
```

Más adelante podemos convertir cada grupo en un agente especializado si el volumen y la complejidad lo justifican.

# 8. Cómo aprovecharíamos los archivos de la hackatón

Aquí tenemos una ventaja importante porque ya disponemos de información estructurada.

| Archivo | Procesamiento | Resultado |
|---|---|---|
| Presupuesto Excel | openpyxl | Partidas, cantidades y precios |
| Cubicaciones Excel | Lectura de celdas y fórmulas | Superficies contractuales de referencia |
| Carta Gantt Excel | Procesamiento estructurado | Actividades y dependencias |
| Carta Gantt XML | Parser XML | Programa de obra |
| Memorias PDF | Extracción de texto + IA | Contexto y especificaciones |
| Plano PDF | Visión multimodal | Referencia espacial |
| DXF | ezdxf | Geometría y capas |
| Resolución SERVIU | Extracción documental | Catálogo de referencias regionales |

Para la hackatón implementaría primero la lectura de Excel, porque proporciona resultados verificables y reduce la incertidumbre.

El agente tendría una herramienta:

```python
import_project_documents(
    budget_file,
    schedule_file,
    specifications_file
)
```

Que produciría una ficha estructurada del proyecto.

```json
{
  "project": "Parque Los Boldos",
  "floors": 3,
  "apartments": 12,
  "work_item": {
    "code": "4.7",
    "description": "Revestimiento cerámico muros de baños",
    "unit": "m2",
    "quantity": 446.28
  },
  "missing_information": [
    "Precio acordado con el subcontratista",
    "Distribución contractual por departamento",
    "Condiciones de pago",
    "Responsable de materiales"
  ]
}
```

Después el agente obtiene la información faltante conversando por WhatsApp.

# 9. Cómo implementaríamos el dashboard

El frontend sería una aplicación web conectada directamente a Supabase Realtime, con permisos por empresa y usuario.

Cada vez que el agente registra un cambio, el tablero se actualiza automáticamente.

```mermaid
sequenceDiagram
    participant M as Maestro
    participant W as WhatsApp
    participant A as Agente
    participant D as Supabase
    participant P as Dashboard

    M->>W: Terminé el departamento 202
    W->>A: Webhook
    A->>D: Consultar asignación
    D-->>A: 36 m² contratados
    A->>D: Registrar avance
    A->>D: Crear tarea de evidencia
    D-->>P: Actualización en tiempo real
    A-->>W: Solicitar respaldo
    W-->>M: Envíame la foto de calidad
```

Esto nos permite hacer algo muy visual durante la presentación.

Mientras una persona del equipo manda un audio desde su teléfono, el jurado observa cómo el edificio cambia de estado en la pantalla.

# 10. Estructura del repositorio

La organizaría así:

```text
bedrock-enterprises/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── agent/
│   │   │   ├── orchestrator.py
│   │   │   ├── context.py
│   │   │   ├── prompts.py
│   │   │   └── policies.py
│   │   │
│   │   ├── tools/
│   │   │   ├── contracts.py
│   │   │   ├── planning.py
│   │   │   ├── operations.py
│   │   │   ├── finance.py
│   │   │   └── communication.py
│   │   │
│   │   ├── integrations/
│   │   │   ├── whatsapp.py
│   │   │   ├── openai.py
│   │   │   └── supabase.py
│   │   │
│   │   ├── events/
│   │   ├── services/
│   │   ├── models/
│   │   └── api/
│   │
│   └── tests/
│
├── frontend/
│   ├── app/
│   ├── components/
│   └── lib/
│
├── supabase/
│   ├── migrations/
│   └── seed.sql
│
├── data/
│   └── demo/
│
└── docs/
```

# 11. Qué haría primero para tener algo funcionando

Construiría una primera versión vertical, desde WhatsApp hasta el tablero.

### Fase 1 — Comunicación

- [ ] Crear entorno de WhatsApp.
- [ ] Configurar webhook público.
- [ ] Recibir y responder mensajes.
- [ ] Procesar notas de voz.
- [ ] Identificar al usuario por teléfono.

### Fase 2 — Memoria

- [ ] Crear proyecto Supabase.
- [ ] Crear tablas.
- [ ] Importar Parque Los Boldos.
- [ ] Registrar trabajadores ficticios.
- [ ] Cargar contrato de ejemplo.
- [ ] Configurar permisos por rol.

### Fase 3 — Inteligencia

- [ ] Implementar agente con Function Calling.
- [ ] Construir contexto dinámico.
- [ ] Registrar avances.
- [ ] Crear tareas.
- [ ] Detectar inconsistencias.
- [ ] Registrar bloqueos.

### Fase 4 — Visualización

- [ ] Mapa del edificio.
- [ ] Estados de los departamentos.
- [ ] Checklist automático.
- [ ] Indicadores financieros.
- [ ] Actualización en tiempo real.

### Fase 5 — Autonomía

- [ ] Motor de eventos.
- [ ] Recordatorios proactivos.
- [ ] Solicitudes de evidencia.
- [ ] Generación de estado de pago.
- [ ] Resumen diario automático.

# 12. Fuentes técnicas

Estas son las referencias que utilizaría para implementar las integraciones.

- [Twilio — WhatsApp Sandbox](https://www.twilio.com/docs/whatsapp/sandbox)
- [Meta — WhatsApp Cloud API](https://developers.facebook.com/docs/whatsapp/cloud-api/)
- [OpenAI — Function Calling](https://developers.openai.com/api/docs/guides/function-calling)
- [OpenAI — Transcripción de audio](https://developers.openai.com/api/reference/resources/audio/subresources/transcriptions/methods/create)
- [OpenAI — Agents SDK](https://openai.github.io/openai-agents-python/)
- [Supabase — Realtime](https://supabase.com/docs/guides/realtime)
- [Supabase — Cron](https://supabase.com/docs/guides/cron)

He contrastado específicamente la documentación de Twilio, Function Calling y transcripción. La arquitectura restante es mi propuesta técnica y todavía requiere pruebas de integración.

---

## Mi recomendación final

Si estuviera desarrollando esto con ustedes, elegiría:

**Python + FastAPI + OpenAI + Supabase + WhatsApp + Next.js.**

Y establecería como primer objetivo técnico conseguir que ocurra esto:

> Un trabajador manda un audio por WhatsApp. El agente reconoce quién es, consulta su obra, interpreta el avance, actualiza la base de datos, modifica el mapa visual, detecta una evidencia faltante y se la solicita automáticamente.

Cuando tengamos funcionando ese ciclo, tendremos la base tecnológica para implementar prácticamente todo el producto que hemos diseñado.