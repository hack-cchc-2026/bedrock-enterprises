Perfecto. Esto cambia una decisión fundamental del producto: **WhatsApp será la interfaz principal de la pyme y el agente será quien opere el sistema de gestión.**

El subcontratista podrá administrar su empresa hablando como lo hace actualmente, mediante audios, mensajes, fotografías y documentos.

La plataforma visual será el reflejo de todo lo que el agente organiza automáticamente.

# 1. La visión del producto

> Un agente de IA que administra las obras del subcontratista desde WhatsApp, organiza a sus trabajadores, controla sus costos, anticipa problemas y prepara sus cobros.

El dueño podría tener una conversación como esta:

**👷 Subcontratista**
> Me acaba de llegar este contrato para instalar cerámica. Te lo mando.

📎 `Contrato_Parque_Los_Boldos.pdf`  
📎 `Presupuesto.xlsx`  
📎 `Carta_Gantt.xlsx`

**🤖 BedRock**
> Revisé los documentos de Parque Los Boldos.
>
> Identifiqué 446,28 m² de revestimiento cerámico de baños, distribuidos en 12 departamentos.
>
> Para organizar la obra necesito confirmar dos cosas:
>
> ¿Cuánto te pagan por m²?  
> ¿La constructora pone los materiales?

**👷 Subcontratista**
> 7.500 el metro y ellos ponen todo. Yo pongo la gente.

**🤖 BedRock**
> Registré un ingreso contractual estimado de $3.347.100.
>
> Con el rendimiento de tu cuadrilla, necesitas aproximadamente 23 jornadas efectivas de instalación.
>
> Voy a revisar el programa de la obra para determinar cuándo tendrás frentes disponibles.
>
> ¿Quieres que prepare la planificación con Carlos y Pedro?

A partir de ahí, el agente comienza a trabajar.

---

# 2. Arquitectura del flujo agéntico

```mermaid
flowchart TB
    A["👷 Dueño de la pyme"]
    B["👷 Maestros y capataces"]
    C["🏢 Constructora"]

    A <-->|Audios, documentos y decisiones| W
    B <-->|Reportes y fotografías| W
    C <-->|Coordinación autorizada| W

    W["🟢 WhatsApp"] <--> O["🧠 Agente coordinador"]

    O <--> M[("Memoria y contexto de la pyme")]

    O --> AG1["📄 Contratos"]
    O --> AG2["📅 Planificación"]
    O --> AG3["🏗️ Operaciones"]
    O --> AG4["💰 Finanzas"]
    O --> AG5["📋 Estados de pago"]

    AG1 --> DB[("Base de datos")]
    AG2 --> DB
    AG3 --> DB
    AG4 --> DB
    AG5 --> DB

    DB --> V["📊 Panel visual automático"]
    DB --> T["⏰ Eventos y vencimientos"]
    T --> O
```

El elemento fundamental es que existen **dos maneras de activar al agente**:

- **Reactiva:** alguien envía un mensaje, audio, foto o documento.
- **Proactiva:** ocurre un evento, vence un plazo, falta información o se detecta una desviación.

La segunda es donde tenemos una oportunidad importante de diferenciarnos.

# 3. El ciclo de vida agéntico completo

| Etapa | Qué hace la persona | Qué hace autónomamente el agente |
|---|---|---|
| 0. Conocer la pyme | Conversa sobre su empresa | Construye su perfil y memoria |
| 1. Incorporar obra | Envía documentos | Extrae condiciones y detecta información faltante |
| 2. Planificar | Confirma recursos | Calcula capacidad, costos, tiempos y escenarios |
| 3. Preparar | Confirma disponibilidad | Organiza requisitos y tareas |
| 4. Coordinar | Autoriza asignaciones | Prepara instrucciones para las cuadrillas |
| 5. Ejecutar | Reporta mediante WhatsApp | Registra avances y evidencias |
| 6. Optimizar | Responde ante excepciones | Detecta bloqueos y propone reasignaciones |
| 7. Controlar | Consulta cuando quiere | Monitorea costos, productividad y plazos |
| 8. Cobrar | Aprueba el documento | Genera y valida el estado de pago |
| 9. Administrar caja | Confirma movimientos | Proyecta compromisos y alerta faltantes |
| 10. Cerrar | Confirma el término | Concilia pendientes y guarda aprendizajes |

# 4. El agente debe tener memoria

Propongo organizar el contexto en cinco niveles.

```text
🧠 MEMORIA DE BEDROCK
│
├── 🏢 Empresa
│   ├── Trabajadores
│   ├── Cuadrillas
│   ├── Costos
│   ├── Herramientas
│   └── Disponibilidad financiera
│
├── 📁 Obras
│   └── Parque Los Boldos
│       ├── Contrato
│       ├── Presupuesto
│       ├── Carta Gantt
│       ├── Condiciones de pago
│       └── Mapa de recintos
│
├── 🏗️ Operaciones
│   ├── Asignaciones
│   ├── Avances diarios
│   ├── Fotografías
│   ├── Interferencias
│   └── Tareas pendientes
│
├── 💰 Finanzas
│   ├── Gastos
│   ├── Anticipos
│   ├── Estados de pago
│   ├── Retenciones
│   └── Compromisos
│
└── 📈 Aprendizaje
    ├── Rendimientos reales
    ├── Costos históricos
    ├── Problemas recurrentes
    └── Desviaciones respecto al plan
```

Esto permite que el agente entienda frases naturales como:

- «Manda a los mismos de ayer».
- «¿Cómo vamos con Los Boldos?».
- «¿Me alcanza para contratar otra pareja?».
- «La constructora todavía no libera el segundo piso».
- «¿Cuánto llevamos ganado?».
- «Prepara lo que vamos a cobrar este mes».

Si existe ambigüedad, el agente pregunta antes de modificar información relevante.

# 5. Cómo funcionaría durante un día real

Esta sería la experiencia que intentaría demostrar en la hackatón.

## 07:30 — Planificación automática

**🤖 BedRock → Dueño**

> ☀️ Buenos días.
>
> Hoy tienes dos maestros disponibles en Parque Los Boldos.
>
> El departamento 204 tiene 19 m² pendientes. Si el frente está disponible, podrían terminarlo hoy.
>
> También falta el respaldo de calidad del 202.
>
> Recomiendo priorizar ambos antes del cierre de mañana.
>
> **[Confirmar planificación]**  
> **[Modificar asignación]**

El agente inició la conversación porque conoce la planificación y el próximo corte.

## 08:00 — Coordinación de trabajadores

Una vez autorizada la planificación:

**🤖 BedRock → Maestro**

> Buenos días, Carlos.
>
> Hoy corresponde terminar los muros de los baños del 204.
>
> Antes de comenzar, confírmame si tienes materiales y el frente está disponible.

**👷 Carlos**

> Todavía no terminan la impermeabilización.

**🤖 BedRock**

> Registré el bloqueo del 204 a las 08:05. ¿Puedes enviarme una foto para dejar respaldo?

El agente registra la interferencia y busca alternativas de trabajo.

## 08:10 — Optimización automática

**🤖 BedRock → Dueño**

> ⚠️ El departamento 204 sigue bloqueado.
>
> Carlos y Pedro están disponibles. Revisaré qué otros recintos liberados existen en el programa.
>
> Mientras tanto, pueden completar la revisión de calidad del 202.
>
> ¿Preparo una solicitud de liberación para la constructora?

Aquí el agente conecta disponibilidad de trabajadores, planificación, evidencias y cobros.

## 16:30 — Registro de avance

**👷 Carlos**

> 🎙️ «Terminamos los baños del 202, revisamos las cerámicas y no hay ninguna soplada. Te mando las fotos».

**🤖 BedRock**

> Registré el reporte de término del 202 y asocié las fotografías a sus 36 m².
>
> Queda pendiente la validación del encargado.

Una vez validado el respaldo, el agente actualiza automáticamente el estado de pago.

## 18:00 — Resumen ejecutivo

**🤖 BedRock → Dueño**

> 📊 **Resumen de Parque Los Boldos**
>
> ✅ 36 m² con respaldo validado hoy.  
> 💰 $202.500 adicionales habilitados para presentar.  
> ⚠️ 19 m² pendientes por impermeabilización.  
> 📋 Estado de pago estimado: $623.025 netos.
>
> Mañana es el cierre. Preparé el borrador con los recintos respaldados.
>
> **[Revisar estado de pago]**  
> **[Ver mapa de obra]**  
> **[Ver pendientes]**

Los montos corresponden al escenario ilustrativo del prototipo.

# 6. ¿Dónde entra lo visual?

Aunque todo se gestione por WhatsApp, tenemos que hacer visible el trabajo del agente.

Propondría tres elementos visuales.

### A. Mapa vivo de la obra

```text
        PARQUE LOS BOLDOS
      Revestimiento cerámico

     ┌──────┬──────┬──────┬──────┐
 P3  │ ⬜301 │ ⬜302 │ ⬜303 │ ⬜304 │
     ├──────┼──────┼──────┼──────┤
 P2  │ 🟩201 │ 🟩202 │ 🟩203 │ 🟥204 │
     ├──────┼──────┼──────┼──────┤
 P1  │ ✅101 │ ✅102 │ ✅103 │ ✅104 │
     └──────┴──────┴──────┴──────┘

 ⬜ Pendiente       🟦 En ejecución
 🟥 Bloqueado       🟨 Sin respaldo
 🟩 Listo           ✅ Reconocido
```

Se podría enviar como imagen por WhatsApp y mantener una versión web interactiva.

### B. Agenda inteligente de la pyme

| Prioridad | Tarea | Responsable | Estado |
|---|---|---|---|
| 🔴 Alta | Liberar departamento 204 | Constructora | Bloqueada |
| 🔴 Alta | Revisar estado de pago | Dueño | Pendiente |
| 🟡 Media | Confirmar materiales | Capataz | En curso |
| 🟢 Normal | Respaldar departamento 202 | Carlos | Completada |

El agente crea, actualiza y cierra las tareas según las conversaciones y evidencias.

### C. Panel financiero

```text
┌──────────────────────────────────────┐
│ PARQUE LOS BOLDOS                    │
│                                      │
│ Contrato              $3.347.100     │
│                                      │
│ Estado de pago actual                │
│ $623.025                             │
│                                      │
│ Potencial por completar              │
│ $213.750                             │
│                                      │
│ Próximo corte              Mañana    │
│                                      │
│ ⚠️ 1 bloqueo afecta tu cobro         │
└──────────────────────────────────────┘
```

Los tres se alimentan del mismo contexto compartido.

# 7. Checklist de autonomía del agente

Para cumplir con la visión 100% agéntica, definiría explícitamente sus capacidades.

| Capacidad | Autonomía |
|---|---|
| Interpretar mensajes y documentos | 🟢 Automática |
| Consultar memoria | 🟢 Automática |
| Detectar información faltante | 🟢 Automática |
| Generar tareas | 🟢 Automática |
| Actualizar indicadores | 🟢 Automática |
| Detectar inconsistencias | 🟢 Automática |
| Enviar recordatorios internos autorizados | 🟢 Automática |
| Preparar estados de pago | 🟢 Automática |
| Replanificar cuadrillas | 🟡 Propone y solicita aprobación |
| Contactar a la constructora | 🟡 Según autorización |
| Modificar condiciones contractuales | 🔴 Decisión humana |
| Aprobar cobros y realizar pagos | 🔴 Decisión humana |

Ser 100% agéntico es compatible con mantener al dueño en control de las decisiones económicas y contractuales.

# 8. Qué construiría para ganar la hackatón

Concentraría el desarrollo en **cinco capacidades demostrables en vivo**.

| Capacidad | Demostración |
|---|---|
| 🧠 Comprensión | Recibe documentos y construye el contexto de la obra |
| 📋 Planificación | Genera automáticamente el checklist y las tareas |
| 💬 Comunicación | Recibe un mensaje de WhatsApp y comprende el avance |
| ⚡ Proactividad | Detecta un problema, crea una tarea y propone una solución |
| 💰 Ejecución | Actualiza el mapa y genera el estado de pago |

Para hacerlo factible, usaría un único agente coordinador con herramientas, una base de datos persistente y un sistema de eventos. Las integraciones de WhatsApp deben considerar las ventanas de conversación y las plantillas aprobadas para iniciar mensajes proactivos.

---

# 9. Una decisión estratégica que necesitamos conversar

Creo que ahora debemos definir **hasta dónde queremos que llegue la autonomía organizacional del agente**.

Veo tres niveles:

### Nivel 1 — Asistente del dueño

El agente conversa únicamente con el subcontratista. El dueño le informa todo y recibe recomendaciones.

### Nivel 2 — Coordinador de la pyme ⭐

El agente conversa individualmente con el dueño, los maestros y los capataces. Recopila información directamente, distribuye tareas autorizadas y mantiene informado al dueño.

### Nivel 3 — Coordinador de la cadena de valor

Además, interactúa con la constructora para gestionar interferencias, solicitar liberaciones, compartir avances y presentar estados de pago autorizados.

**Mi recomendación es construir el nivel 2 para la hackatón y demostrar una interacción del nivel 3.** Esto conecta directamente con el Track 3 de agentes para la cadena de valor.

La pregunta clave que les plantearía es:

**¿Se imaginan que cada trabajador tenga una conversación individual con el mismo agente de WhatsApp, que sepa quién es, en qué obra trabaja, qué tiene asignado y qué información puede consultar?**

Porque, si esa es la visión, podemos construir una solución bastante potente donde el agente se convierte en el centro de coordinación de toda la pyme y cada participante recibe una experiencia personalizada según su rol.
