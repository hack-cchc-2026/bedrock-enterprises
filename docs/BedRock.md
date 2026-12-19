# BedRock · Flujo de trabajo y contexto del MVP

**Decisión vigente.** El maestro solo envía mensajes, audios y fotos por WhatsApp. El responsable de la obra, sea capataz o dueño, recibe la información organizada por el agente. El maestro no tiene que aprender comandos, confirmar formularios, clasificar gastos ni administrar tareas. La instalación de baldosas es el ejemplo del MVP.

El dueño suele trabajar también en terreno y atender a varias constructoras. Al final del día tiene que reconstruir quién hizo qué, en cuál obra, con qué respaldo y cuánto queda por cobrar. Si esa reconstrucción se posterga, se atrasan los estados de pago. BedRock busca que cada mensaje deje la bitácora y el próximo corte más completos.

## Flujo vigente en orden

1. **Recibir el contrato adjudicado.** El responsable aporta el contrato, presupuesto y programa. El agente identifica constructora, obra, partida, cantidades, precio, condiciones de medición, calidad, descuentos, corte y plazo de pago. Vincula cada regla con su fuente y consulta al responsable sobre faltantes.
2. **Planificar por día.** Restar el avance reconocido físicamente de la cantidad por ejecutar. Dividir el saldo por jornadas disponibles y comparar la meta diaria con el frente liberado. Calcular parejas necesarias redondeando hacia arriba la meta dividida por el rendimiento por pareja. Si faltan frentes, alertar al responsable antes de sumar personal. Comprobar que las personas estén disponibles entre obras y distinguir maestros de ayudantes.
3. **Recibir el reporte.** El maestro manda un mensaje normal. Para el piloto se propone un número de WhatsApp conectado al sistema que entrega el reporte organizado al responsable. Si se mantiene un chat privado existente, el responsable puede reenviar el mensaje. El agente solo procesa contenido que recibe por un canal integrado.
4. **Traducir y ordenar.** Conservar el original, transcribir audios y asociar fotos. Identificar fecha, obra, remitente, compañeros mencionados, sector, cantidad diaria o acumulada, unidad, horas, gastos y bloqueos. Consultar al responsable cuando dos obras tengan un 202 o falte un dato decisivo. Mantener el registro pendiente hasta aclararlo.
5. **Actualizar el seguimiento.** Comparar plan y ejecución por día, persona y obra. Separar personal asignado, asistencia confirmada y horas de espera. Un mensaje no acredita una jornada completa. Cruzar costos confirmados con avance, registrar boletas una sola vez y distinguir costo estimado, gasto efectivo y dinero recibido.
6. **Desencadenar acciones.** Crear pendientes internos, recalcular proyecciones, avisar al responsable y preparar documentos. Las decisiones de personal, aceptación de calidad y envíos a terceros quedan en manos autorizadas.
7. **Cerrar el día y el período.** Entregar por WhatsApp un resumen por obra y otro consolidado al dueño. Antes del corte conciliar cantidades, evidencias, extras e histórico. Preparar un borrador para revisión y seguir cada estado hasta el abono y devolución de retenciones.

| Señal recibida | Acción automática | Qué recibe el responsable |
|---|---|---|
| Audio con avance y fotos | Asociar al recinto y verificar tope y duplicados | Avance actualizado y evidencia por revisar |
| Falta material o acceso | Abrir incidencia, registrar desde cuándo y buscar frentes disponibles | Alternativas para mañana y costo estimado si hay horas confirmadas |
| Foto sin ubicación clara | Guardar provisionalmente sin imputar a una obra | Pregunta concreta para clasificarla |
| Reporte ausente al cierre | Marcar falta de información, sin asumir ausencia ni avance cero | Lista de sectores sin reporte |
| Vence el corte | Contrastar acumulado validado con líneas ya reconocidas o en revisión | Borrador y pendientes ordenados por fecha e impacto |
| Aviso de pago aprobado | Actualizar seguimiento de cobro | Fecha prevista, sin aumentar el efectivo hasta confirmar abono |

### Ejemplo de baldosa

“Hoy con Pedro terminamos el 202 y dejamos el 204 a la mitad. Faltó adhesivo”. El agente identifica a los participantes, registra dos avances y abre una incidencia de materiales. Si esos lotes miden 36 y 38 m² y ambos partían de cero, se informan 55 m² físicos. Si el 204 ya estaba al 50%, su avance adicional es cero. Con una regla de lotes completos y un respaldo aún pendiente para el 202, el cobro se mantiene igual. El responsable recibe el motivo y las dos acciones prioritarias.

Las dimensiones de la baldosa pueden venir en cm. Una pieza de 30 × 60 cm cubre nominalmente 0,18 m². La medición para cobrar depende del contrato, los cortes, vanos y superficie aceptada. El caso documental de Parque Los Boldos corresponde a muros de baños. Su distribución por departamento es ilustrativa.

### Estado técnico y lectura de los antecedentes

El repositorio ya contiene un [bot de boletas](../bot-whatsapp/README.md) con WhatsApp de Meta, Claude y SQLite. Se puede evaluar reutilizar su recepción de archivos para gastos. La arquitectura con Twilio, OpenAI y Supabase es una propuesta. Las automatizaciones descritas a continuación son objetivos de producto. El prototipo local simula reportes y revisiones.

Los apartados siguientes conservan la evolución de la propuesta. En caso de conflicto prevalece el flujo vigente de arriba. Las puertas, la cotización previa, la interacción dirigida al maestro y las asignaciones autónomas corresponden a alternativas anteriores. Las cifras de distintos escenarios no se suman.

- [Plan de ejecución y guion](#plan-de-ejecución-y-guion)
- [Antecedentes de producto](#antecedentes-de-producto)
- [Flujo original de WhatsApp](Flujo_agentico_WhatsApp.md)
- [Propuesta técnica original](Implementacion_BedRock.md)

## Plan de ejecución y guion

# BedRock | Qué falta para cobrar
**Plan de MVP · Hack CChC 2026 · Track 3**  


> Mañana es el corte. El capataz acaba de reportar 55 m² nuevos. ¿Por qué el monto del estado de pago sigue igual?

La pyme necesita saber hoy qué respaldar, dónde enviar a la cuadrilla y qué puede presentar sin repetir un cobro. La constructora necesita conciliar el avance con el corte anterior. **Una misma fila por departamento y partida permite resolver ambas tareas.**

## 1. La decisión de producto

Una obra, una pyme, una partida y dos cortes. El dueño empieza con un subcontrato aceptado. El maestro sigue usando mensajes. El agente convierte cada reporte en avance confirmado, busca diferencias con lo ya reconocido y crea tareas con responsable, fecha e impacto en pesos. El dueño revisa el borrador y decide si lo comparte.

| Alternativa | Qué resuelve | Decisión para la hackatón |
|---|---|---|
| Comparar precios con SERVIU | Encontrar partidas parecidas | Posponer. La región y el alcance del precio cambian el resultado. |
| Optimizar cuadrillas | Elegir dónde trabajar mañana | Incluir una decisión puntual. Confirmar si hay frente para terminar 19 m² en el 204. |
| Conciliar reporte, respaldo e histórico | Encontrar qué se puede presentar y qué falta | Construir primero. La mentoría describe diferencias históricas y el jurado puede comprobar cada peso. |

**Rutina diaria.** A primera hora, la cuadrilla confirma acceso y materiales para el 204. Al cierre, el capataz envía su reporte y confirma la interpretación. El dueño ve los pendientes ordenados por vencimiento e impacto. En la reunión con la constructora lleva solo los recintos observados, su evidencia autorizada y el detalle del período. Si el 204 está bloqueado, registra causa, hora y responsable de liberar el frente. La tarea cambia a pedir liberación y el monto queda fuera.

## 2. Qué aportan los documentos

| Fuente | Uso verificable | Límite |
|---|---|---|
| ZIP, LEEME y ARQ-01 del proyecto B | Parque Los Boldos, San Pedro de la Paz, 3 pisos y 12 departamentos. Usar la planta para ubicar los cuatro departamentos por piso. | Proyecto ficticio. La grilla representa el edificio de manera esquemática. |
| B, 01 Presupuesto, partida 4.7, fila 39 | Revestimiento cerámico de muros de baños. Cubicaciones E39 toma Parámetros C24 y C27. 74,38 m × 2 m × 3 = **446,28 m²**. | El precio de 1,131 UF/m² incluye materiales, mano de obra y equipos. La tarifa de la pyme requiere su propio acuerdo. |
| B, 02 Carta Gantt, Programa filas 21, 26 y 31 | Vincular cada piso a la actividad de cielos, revestimientos y pinturas. El piso 2 tiene 12 días programados para ese conjunto. | Confirmar la ventana efectiva del ceramista y la fecha del estado de pago. El avance de esa actividad agrupa varios oficios. |
| Resolución Exenta 509, 9 de marzo de 2026, pág. 7 | Magallanes, programas de mejoramiento de viviendas y barrios y asentamientos precarios. D 04, código 90005, cerámica de muros 20 × 30, m². Usar como ejemplo de correspondencia por unidad y descripción. | Verificar formato, región, inclusiones y fecha antes de comparar. No aplicar este precio al proyecto del Biobío. |
| Mentorías y flujo por m² | Proactividad, control de acumulados, uso de WhatsApp y Excel, límites del contrato. | La prevalencia del problema y el ahorro siguen por validar. |

**Dato faltante crítico.** El ZIP no trae el subcontrato de esta pyme, su desglose de baños ni sus estados de pago previos. Para el piloto pedir una fila anonimizada de cada uno. Evitar mezclar la evaluación de la inmobiliaria con la caja del subcontratista. Reservar el proyecto A para probar otro tamaño de edificio después del evento.

## 3. Caso demostrable y números de control

La maqueta reemplaza el ejemplo original de 960 m² por la partida 4.7 del proyecto B. Para cada piso se simulan lotes de 36, 36, 38,76 y 38 m² de muros por departamento. Total por piso de 148,76 m². En terreno se debe validar la medición por baño, los vanos y la regla de parciales antes de activar el mapa.

En el ejemplo se pactan $7.500 CLP/m² sin IVA por instalación, lotes completos con respaldo revisado, devolución del 20% sobre el bruto con anticipo recibido y saldo suficiente, y retención del 5% sobre el bruto. El corte 01 reconoció el piso 1. El corte 02 parte con 201 y 203 listos. Las fechas son de demostración.

| Evento | Instalado acumulado | Presentable en corte 02 | Bruto del corte | Neto estimado |
|---|---:|---:|---:|---:|
| Antes del mensaje | 223,52 m² | 74,76 m² | $560.700 | $420.525 |
| 202 completo sin respaldo y 204 al 50% | 278,52 m² | 74,76 m² | $560.700 | $420.525 |
| Encargado valida respaldo del 202 | 278,52 m² | 110,76 m² | $830.700 | $623.025 |
| Cuadrilla termina y respalda 204 | 297,52 m² | 148,76 m² | $1.115.700 | $836.775 |

**La decisión de hoy.** Pedir el registro del 202 mientras el equipo sigue en obra. Ese paso habilita $202.500 netos estimados sin instalar más. En paralelo confirmar cancha para los 19 m² restantes del 204. Si el ritmo de referencia de 20 m² diarios se cumple, queda un margen de solo 1 m² en una jornada. Si falta acceso, documentar la espera. Los $416.250 potenciales incluyen terminar trabajo pendiente. No son ahorro, ganancia ni dinero depositado.

## 4. Construcción en 20 horas de reloj

Supuesto de planificación de dos personas y una ventana cercana a las 22 horas mencionadas en la mentoría. Reservar las últimas dos horas para imprevistos. Reutilizar tablero.html como interfaz inicial. La versión entregada simula el reporte y las revisiones en memoria, calcula montos y descarga el detalle bruto. Las siguientes tareas convierten la maqueta en MVP.

| Horas | Persona A · Datos y agente | Persona B · Interfaz y validación | Prueba al integrar |
|---|---|---|---|
| 0–2 | Preparar 12 lotes, contrato de ejemplo e histórico en SQLite. | Revisar con un mentor medición, respaldo y formato de cobro. Ajustar textos. | El total coincide con E39 y el piso 1 está cerrado. |
| 2–6 | Implementar reglas de acumulado, descuentos y consultas por lote. | Conectar mapa, detalle, ingreso de texto y confirmación. | Un mensaje confirmado actualiza el mapa y persiste al recargar. |
| 6–10 | Extraer con IA departamento, partida, porcentaje y dudas. Conservar mensaje original. | Mostrar propuesta editable, adjuntar evidencia y revisar. | “El baño va a la mitad” pide departamento y deja el saldo intacto. |
| 10–13 | Crear tareas al confirmar y revisar pendientes 24 h antes del corte. | Bandeja de tareas con fecha, responsable, impacto y acción. | El aviso aparece sin pregunta y se cierra al validar el respaldo. |
| 13–16 | Conciliar histórico por lote y generar detalle con referencias al respaldo autorizado. | Vista previa para constructora y descarga compatible con Excel. | Repetir el mensaje y agregar el 102 no inflan el total. |
| 16–18 | Probar fallos y reinicio con datos locales. | Prueba con usuario sin explicarle los botones. | Identifica el pendiente y genera el borrador en menos de 90 segundos. |
| 18–20 | Congelar versión y preparar copia local. | Ensayar tres veces, grabar respaldo y ajustar relato. | Demo de tres minutos reproducible sin internet con transcripción de respaldo identificada. |

**Si quedan solo seis horas**, dedicar dos a sustituir el mensaje fijo por texto libre con extracción y confirmación, dos a guardar eventos y validar duplicados, una a la alerta y una a ensayo. Conservar el CSV actual. Si WhatsApp ya está habilitado, conectar el webhook a la misma entrada de texto. En otro caso usar el formulario y explicarlo. Voz, lectura automática de PDF, análisis de fotos, otras obras, facturación, SII, ERP y proyección global de caja quedan fuera del camino crítico.

## 5. Contrato técnico mínimo

Un servicio web, SQLite y un modelo que interpreta lenguaje. El servidor calcula cantidades y dinero. El agente puede proponer cambios y abrir tareas internas. El capataz confirma el avance, el encargado revisa evidencia y el dueño autoriza cualquier envío externo.

1. **Entrada.** POST /reportes recibe obra, remitente, identificador externo y texto. El modelo devuelve una lista de lote, fracción acumulada, fragmento de origen y dudas. Si falta el departamento, hay varias partidas posibles o el mensaje confunde avance diario con acumulado, pedir aclaración.
2. **Registro.** Guardar contrato versionado, lote, evento, evidencia, tarea y línea de corte. Clave del lote por obra, partida, departamento y recinto. Registrar fecha, autor y origen. Al confirmar, actualizar en una transacción. Bloquear duplicados por mensaje y por avance acumulado. Para corregir una baja, exigir un ajuste trazable.
3. **Cálculo.** Usar centésimas de m² y pesos con redondeo contractual. Para cada lote elegible restar lo reconocido previamente del acumulado validado. Bloquear diferencias negativas, exceso sobre el máximo y líneas ya presentadas pendientes de resolución. Conciliar abonos aparte. Limitar la devolución al saldo de anticipo. Sin reglas confirmadas, mostrar pendiente de revisión.
4. **Acción.** Al confirmar o acercarse el corte, crear una sola tarea por lote, motivo y período. Si falta respaldo, preparar “¿Puedes subir el registro de calidad del 202 antes de las 18:00?”. Cerrar al validar y recalcular. Una foto sola no certifica calidad.
5. **Salida.** GET /cortes/2 muestra anterior, acumulado, actual, precio, descuentos y neto. Exportar solo campos autorizados. El maestro ve sus tareas. La constructora recibe el detalle autorizado de su contrato. Sueldos, costos, caja, margen y conversaciones internas permanecen privados. Separar borrador, presentado, observado, aprobado, facturado y abonado.

## 6. Guion de tres minutos

- **0:00–0:25** Abrir con la pregunta de los 55 m². Mostrar la fila 39 del presupuesto y el piso ya reconocido.
- **0:25–1:05** Ingresar “Terminamos los muros de los baños del 202. El 204 va a la mitad”. Confirmar. El avance sube y el neto queda igual. Dejar que el jurado identifique el motivo en el mapa.
- **1:05–1:45** Abrir la tarea que apareció sola. Revisar el respaldo del 202. Mostrar el salto de $202.500 y explicar quién debe terminar el 204.
- **1:45–2:20** Invitar a alguien a repetir el reporte y a intentar incluir el 102. Mostrar la referencia al corte 01 y los $270.000 brutos excluidos.
- **2:20–3:00** Descargar el detalle y seguir una fila hasta su origen. Cerrar con “El maestro reporta una vez. El dueño sabe qué resolver hoy. La constructora puede revisar cada metro”.

## 7. Validar antes de prometer impacto

Pedir a un subcontratista que traiga su último estado observado y a un revisor que señale qué evidencia habría aceptado. Probar el mismo cierre con su método habitual y con BedRock. Medir minutos de preparación, diferencias de cantidad detectadas, pendientes resueltos antes del corte y observaciones en primera revisión. Registrar tamaño de muestra y no extrapolar.

**Criterio de salida.** Las cuatro filas de control cuadran, ningún reporte repetido cambia el saldo, un exceso de 37 m² sobre el lote de 36 queda bloqueado, una ambigüedad requiere confirmación y el CSV excluye costos internos. Un revisor puede explicar el monto del 202 sin pedir al dueño que reconstruya el chat.


## Antecedentes de producto

<details>
<summary>Ciclo inicial y mentoría</summary>

Ya tengo el contexto de ambos documentos. Los tomaré como base para la planificación del producto.

## Visión del producto

**Un asistente agéntico y proactivo para pymes subcontratistas de la construcción**, que las acompañe desde la cotización hasta el cierre de cada obra, protegiendo su rentabilidad y liquidez.

## Ciclo de vida agéntico

| Etapa | Responsabilidad del agente |
|---|---|
| 1. Cotización | Calcular costos, provisiones y margen mínimo. |
| 2. Contratación | Interpretar cláusulas y detectar riesgos. |
| 3. Planificación | Dimensionar cuadrillas, recursos y caja. |
| 4. Preparación | Verificar la disponibilidad de los frentes de trabajo. |
| 5. Ejecución | Registrar avances y evidencias mediante WhatsApp. |
| 6. Cobranza | Generar y validar estados de pago. |
| 7. Cumplimiento | Gestionar obligaciones laborales y tributarias. |
| 8. Tesorería | Anticipar déficits de caja y vencimientos. |
| 9. Rentabilidad | Detectar desviaciones y recomendar decisiones. |
| 10. Cierre | Gestionar finiquitos, retenciones y aprendizaje para futuras obras. |

## Foco recomendado para el MVP

Una pyme instaladora de **400 puertas**, con cuatro capacidades funcionando en vivo.

- **Cotización inteligente.** Detectar cuándo un contrato genera pérdidas.
- **Seguimiento en terreno.** Procesar reportes de voz y detectar desviaciones.
- **Estado de pago automático.** Consolidar avances y prevenir errores de cobro.
- **Alertas proactivas.** Anticipar problemas de liquidez sin esperar una consulta.

Como principios transversales mantendría la privacidad financiera de la pyme, la trazabilidad de las decisiones y la posibilidad de gestionar múltiples obras.

**El diferenciador central es la proactividad.** El agente sabe cuándo intervenir, qué información necesita y qué acción recomendar.

</details>

<details>
<summary>Selección del caso y prototipo</summary>

# BedRock — El asistente que ayuda a la pyme a cobrar

Después de cruzar las dos mentorías, el flujo por m², la resolución SERVIU y los documentos de la hackatón, mi recomendación es **concentrar el MVP en transformar el avance de terreno en trabajo respaldado y listo para cobrar.**

Preparé un plan de desarrollo y un prototipo interactivo para que puedan visualizar la propuesta.


## 1. Así imagino el producto


El dueño de la pyme abre su tablero y puede responder inmediatamente cinco preguntas.

- ¿Cuánto hemos avanzado?
- ¿Cuánto podemos cobrar?
- ¿Qué nos impide cobrar el resto?
- ¿Qué tiene que hacer cada trabajador?
- ¿Qué debemos resolver antes del cierre?

Cada departamento representa una unidad de trabajo con su avance, respaldo, responsable y valor económico.

## 2. El caso que presentaría al jurado

Utilizaría el **Condominio Parque Los Boldos**, incluido en la documentación ficticia oficial de la hackatón.

| Característica | Valor |
|---|---:|
| Pisos | 3 |
| Departamentos | 12 |
| Especialidad | Revestimiento cerámico de baños |
| Partida presupuestaria | 4.7 |
| Superficie total | 446,28 m² |
| Precio de instalación simulado | $7.500/m² |

La superficie proviene del Excel proporcionado. El precio del subcontrato, las condiciones comerciales y la distribución por departamento son supuestos demostrativos.

## 3. El momento que puede diferenciar la demo

El maestro manda un audio por WhatsApp.

> «Terminamos los muros de los baños del 202. El 204 va a la mitad».

El agente interpreta el mensaje, actualiza el mapa y detecta dos pendientes.

| Acción | Impacto neto estimado |
|---|---:|
| Respaldar el trabajo terminado del 202 | +$202.500 |
| Terminar y respaldar el 204 | +$213.750 |
| **Total potencial adicional** | **+$416.250** |

Automáticamente organiza las tareas de la cuadrilla y prepara el estado de pago.

Además, si alguien intenta cobrar nuevamente el departamento 102, detecta que ya fue reconocido en el corte anterior.

**Aquí está el valor del producto.** Un mensaje de terreno se convierte en información operativa, tareas concretas y una decisión financiera.

## 4. Qué construiría para la hackatón

| Funcionalidad | Prioridad |
|---|---|
| Mapa visual interactivo de la obra | 🔴 Imprescindible |
| Interpretación de reportes mediante IA | 🔴 Imprescindible |
| Organización automática de pendientes | 🔴 Imprescindible |
| Estado de pago automático | 🔴 Imprescindible |
| Detección de inconsistencias históricas | 🔴 Imprescindible |
| Alertas proactivas | 🔴 Imprescindible |
| Integración real con WhatsApp | 🟡 Si hay tiempo |
| Proyección de caja y rentabilidad | 🟡 Segunda etapa |
| Integraciones tributarias y ERP | ⚪ Futuro |

## 5. Plan de ejecución

Asumiendo dos desarrolladores y unas 20 horas disponibles.

| Horas | Objetivo |
|---|---|
| 0–2 | Preparar datos y reglas contractuales |
| 2–6 | Construir mapa y motor de cálculos |
| 6–10 | Integrar IA para interpretar reportes |
| 10–13 | Automatizar pendientes y alertas |
| 13–16 | Generar estados de pago y validar históricos |
| 16–18 | Pruebas y correcciones |
| 18–20 | Ensayar la presentación |

El documento completo incluye arquitectura, reparto del trabajo, criterios de aceptación, riesgos y un guion de presentación de tres minutos.

## 6. Cómo aprovecharía los nuevos archivos

- **Presupuesto Excel.** Para obtener las partidas y cubicaciones.
- **Carta Gantt.** Para contextualizar las actividades y detectar desviaciones.
- **Planos.** Para sustentar la representación visual de la obra.
- **Resolución SERVIU.** Para identificar partidas comparables. Sus precios corresponden a Magallanes y programas específicos, por lo que evitaría utilizarlos directamente como tarifas del subcontratista.

---

**Mi recomendación estratégica para ganar:** demostrar una tarea completa, verificable y económicamente relevante para ambos lados de la cadena.

El prototipo que preparé ya permite simular reportes, resolver pendientes, comprobar duplicados, recalcular montos y descargar el detalle en CSV. Verifiqué los cálculos. La integración con IA, WhatsApp y la persistencia de datos quedan contempladas en el plan de implementación.

> **BedRock convierte los reportes de terreno en trabajo organizado, respaldado y listo para cobrar.**

</details>

<details>
<summary>Checklist, contexto y alternativas</summary>

Creo que tenemos que pensar BedRock como **un jefe de proyecto virtual para las pymes subcontratistas**, que conoce su empresa, entiende sus contratos, organiza su trabajo y se anticipa a los problemas.

La pregunta que debería guiar nuestro diseño es:

> Si una pyme pudiera contratar a una persona para administrar su obra, ¿qué trabajo le delegaría todos los días?

A partir de eso, propongo que conversemos sobre el siguiente flujo.

# 1. ¿Cómo se vería el flujo agéntico?

```mermaid
flowchart TD
    A["🏢 Perfil de la pyme"] --> B["📄 Contrato aceptado"]
    B --> C["🧠 Agente interpreta el proyecto"]
    C --> D["📋 Genera planificación y checklist"]
    D --> E["👤 Dueño revisa y confirma"]
    E --> F["🏗️ Ejecución de la obra"]

    F --> G["💬 Reportes de WhatsApp"]
    G --> H["🧠 Agente actualiza el contexto"]
    H --> I{"¿Detecta problemas?"}

    I -->|Sí| J["⚠️ Genera tareas y recomendaciones"]
    I -->|No| K["📊 Actualiza avance"]
    J --> K

    K --> L{"¿Se acerca el corte?"}
    L -->|No| F
    L -->|Sí| M["💰 Prepara estado de pago"]

    M --> N["👤 Dueño aprueba"]
    N --> O["📈 Seguimiento de cobro y caja"]
    O --> P{"¿Terminó la obra?"}

    P -->|No| F
    P -->|Sí| Q["✅ Cierre y aprendizaje"]
    Q --> A
```

Lo interesante es que el agente mantiene un ciclo continuo de **observar, interpretar, decidir, actuar y verificar**.

# 2. El contexto como cerebro del agente

Para mí, esta es la parte más importante del producto. Cada recomendación debe depender de lo que el agente sabe de la pyme y de la obra.

| Contexto | Qué contiene | Cómo influye |
|---|---|---|
| 🏢 Empresa | Trabajadores, costos, herramientas, caja | Determina su capacidad real |
| 📄 Contractual | Precios, plazos, multas, retenciones | Define obligaciones y reglas de cobro |
| 🏗️ Obra | Planos, cubicaciones, pisos, departamentos | Permite localizar y medir el trabajo |
| 📅 Temporal | Carta Gantt, fechas de corte, vencimientos | Determina cuándo actuar |
| 👷 Operacional | Reportes, fotografías, bloqueos | Actualiza lo que realmente ocurre |
| 💰 Financiero | Gastos, anticipos, pagos, compromisos | Permite anticipar problemas de liquidez |
| 🧠 Histórico | Rendimientos, errores, obras anteriores | Mejora las recomendaciones futuras |

### Un ejemplo de por qué importa el contexto

El maestro escribe:

> «Hoy hicimos 15 metros».

El agente podría llegar a conclusiones muy distintas.

| Contexto conocido | Interpretación del agente |
|---|---|
| Se esperaban 20 m² diarios | Avance bajo lo planificado |
| Solo había 15 m² disponibles | Se completó todo el frente disponible |
| El recinto tiene 12 m² | Posible inconsistencia |
| Esos metros ya fueron reportados | Posible duplicación |
| Mañana es el corte y falta evidencia | Priorizar el respaldo |
| El contrato excluye trabajos parciales | Revisar si conviene terminar un recinto |

**El mismo mensaje genera decisiones diferentes dependiendo del contexto.** Esa es una característica que vale la pena demostrar al jurado.

# 3. Checklist inteligente del ciclo de vida

Yo haría que el agente genere un checklist dinámico para cada obra. Cada tarea tendría responsable, fecha, estado, evidencia e impacto económico cuando corresponda.

## Etapa 1 — Conocer a la pyme

*Se realiza una vez y se actualiza cuando cambia la empresa.*

- [ ] Registrar especialidad.
- [ ] Registrar trabajadores y cuadrillas.
- [ ] Registrar costos por jornada.
- [ ] Registrar rendimiento estimado.
- [ ] Registrar herramientas y recursos.
- [ ] Registrar disponibilidad de caja.
- [ ] Registrar otras obras activas.

**Resultado:** perfil operacional de la empresa.

## Etapa 2 — Entender el contrato

*Se activa cuando la pyme incorpora una obra adjudicada.*

- [ ] Cargar contrato.
- [ ] Cargar presupuesto aceptado.
- [ ] Cargar carta Gantt.
- [ ] Identificar partidas contratadas.
- [ ] Extraer cantidades y precios unitarios.
- [ ] Identificar cómo se mide el avance.
- [ ] Identificar anticipos y retenciones.
- [ ] Identificar requisitos documentales.
- [ ] Identificar multas y vencimientos.
- [ ] Confirmar reglas con el dueño.

**Resultado:** ficha inteligente del proyecto.

El agente debería detectar información faltante y preguntar solamente lo necesario para continuar.

## Etapa 3 — Organizar la obra

- [ ] Generar mapa de recintos.
- [ ] Distribuir cantidades por departamento.
- [ ] Calcular capacidad de las cuadrillas.
- [ ] Proponer planificación semanal.
- [ ] Estimar costos de ejecución.
- [ ] Proyectar necesidades de caja.
- [ ] Generar checklist de inicio.
- [ ] Confirmar disponibilidad de los frentes.

**Resultado:** un plan de trabajo ejecutable.

## Etapa 4 — Administrar el día a día

*Aquí vive la mayor parte de la experiencia del usuario.*

- [ ] Solicitar reporte diario si está pendiente.
- [ ] Interpretar mensajes de los maestros.
- [ ] Identificar recinto y cantidad ejecutada.
- [ ] Registrar fotografías y evidencias.
- [ ] Detectar interferencias.
- [ ] Comparar rendimiento con planificación.
- [ ] Actualizar el mapa de avance.
- [ ] Generar pendientes para mañana.
- [ ] Notificar al dueño si necesita intervenir.

**Resultado:** la pyme termina el día organizada.

## Etapa 5 — Preparar el cobro

- [ ] Revisar recintos terminados.
- [ ] Identificar respaldos faltantes.
- [ ] Validar cantidades contractuales.
- [ ] Descontar avances reconocidos anteriormente.
- [ ] Revisar trabajos adicionales.
- [ ] Verificar documentación exigida.
- [ ] Calcular retenciones y devolución del anticipo.
- [ ] Generar borrador del estado de pago.
- [ ] Solicitar aprobación del dueño.
- [ ] Registrar observaciones de la constructora.

**Resultado:** estado de pago trazable y revisable.

## Etapa 6 — Controlar las finanzas y cerrar

- [ ] Registrar pagos recibidos.
- [ ] Alertar sobre compromisos próximos.
- [ ] Actualizar rentabilidad proyectada.
- [ ] Controlar retenciones pendientes.
- [ ] Revisar obligaciones de cierre.
- [ ] Guardar rendimientos reales.
- [ ] Generar resumen final de la obra.

# 4. ¿Qué vería el dueño de la pyme?

Me imagino algo parecido a esto como pantalla principal.

```text
 BEDROCK                                  Buen día, Carlos

 ┌────────────────────────────────────────────────────┐
 │ 🤖 TU ASISTENTE                                    │
 │                                                    │
 │ Mañana cierra el estado de pago.                   │
 │ Hay $202.500 que puedes incorporar si completas   │
 │ el respaldo del departamento 202.                 │
 │                                                    │
 │ [ Revisar pendiente ]   [ Ver planificación ]     │
 └────────────────────────────────────────────────────┘

 MIS OBRAS

 🟢 Parque Los Boldos          62% de avance
 🟡 Mirador Los Aromos         Frente bloqueado

 ──────────────────────────────────────────────────────

 HOY                                      3 pendientes

 🔴 Solicitar evidencia del 202          Capataz
 🟠 Confirmar acceso al 204              Encargado
 🟡 Revisar estado de pago               Carlos

 ──────────────────────────────────────────────────────

 MAPA DE OBRA · PARQUE LOS BOLDOS

 Piso 3     ⬜ 301    ⬜ 302    ⬜ 303    ⬜ 304

 Piso 2     🟩 201    🟨 202    🟩 203    🟦 204

 Piso 1     ✅ 101    ✅ 102    ✅ 103    ✅ 104

 ──────────────────────────────────────────────────────

 💰 LISTO PARA PRESENTAR                  $420.525
 📋 PENDIENTE DE RESPALDO                 $202.500
 🔨 PENDIENTE DE TERMINAR                 $213.750
```

*Cifras y estados ilustrativos.*

El maestro sigue usando WhatsApp. El dueño tiene una interfaz que organiza todas las dimensiones de su empresa.

# 5. ¿Cuántos agentes necesitamos realmente?

Para la hackatón construiría **un agente coordinador con cinco herramientas especializadas**.

```mermaid
flowchart TB
    U["WhatsApp / Plataforma web"] --> A["🧠 Agente coordinador"]

    A --> B["📄 Interpretar documentos"]
    A --> C["📅 Planificar tareas"]
    A --> D["🏗️ Registrar avances"]
    A --> E["💰 Calcular cobros"]
    A --> F["🔔 Generar alertas"]

    B --> G[("Contexto compartido")]
    C --> G
    D --> G
    E --> G
    F --> G
```

Esto nos permite construir algo factible manteniendo una experiencia agéntica.

| Componente | Tecnología responsable |
|---|---|
| Interpretación de mensajes | IA |
| Comprensión de contratos | IA con revisión humana |
| Generación de recomendaciones | IA con contexto |
| Cálculos financieros | Código determinístico |
| Validación de cantidades | Reglas de negocio |
| Memoria de la obra | Base de datos |
| Alertas automáticas | Eventos y tareas programadas |
| Aprobaciones | Personas |

# 6. ¿Qué construiría efectivamente en el MVP?

Aquí es donde debemos ser disciplinados.

| Funcionalidad | MVP | Futuro |
|---|:---:|:---:|
| Perfil de empresa precargado | ✅ | |
| Contrato de ejemplo | ✅ | |
| Checklist generado según contexto | ✅ | |
| Mapa interactivo | ✅ | |
| Recepción de mensajes | ✅ | |
| Actualización automática de avance | ✅ | |
| Creación automática de tareas | ✅ | |
| Estado de pago | ✅ | |
| Alertas proactivas | ✅ | |
| Optimización avanzada de cuadrillas | | ✅ |
| Contabilidad completa | | ✅ |
| Integración SII | | ✅ |
| Gestión avanzada de múltiples obras | | ✅ |
| Lectura automática de planos CAD | | ✅ |

# 7. La decisión que me gustaría que tomemos juntos

Veo tres posibles identidades para el producto.

| | A. Administrador de obra | B. Asistente financiero | C. Jefe de proyecto virtual |
|---|---|---|---|
| Principal preocupación | Qué hacer hoy | Cuándo voy a cobrar | Cómo cumplir y ganar dinero |
| Centro visual | Mapa y tareas | Caja y cobros | Planificación, tareas y alertas |
| Usuario principal | Capataz | Dueño | Dueño de la pyme |
| Dificultad del MVP | Media | Media | Media-alta |
| Potencial de expansión | Alto | Alto | Muy alto |

**Mi preferencia es C**, usando el flujo de avance hacia el estado de pago como primera demostración funcional.

Pero antes de cerrar la idea, me gustaría que discutamos estas tres preguntas:

1. **¿Queremos que el agente le diga al dueño qué tiene que hacer cada día o que también organice y asigne automáticamente el trabajo de sus maestros?**
2. **¿Queremos que la experiencia principal sea un tablero visual con un asistente integrado o una conversación con el agente que vaya construyendo el tablero?**
3. **¿Qué queremos que recuerde el jurado?** ¿Que ayudamos a las pymes a cobrar, que evitamos que pierdan dinero o que les damos la capacidad administrativa que hoy solo tienen las grandes constructoras?

Personalmente, creo que esa última propuesta tiene muchísimo potencial como visión de producto, siempre que podamos demostrarla con un problema concreto y funcionando en vivo.

</details>

<details>
<summary>WhatsApp, memoria y autonomía</summary>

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

</details>

<details>
<summary>Implementación, arquitectura y fuentes</summary>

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

</details>

<details>
<summary>Seguimiento diario y gestión de varias obras</summary>

Sí, ahora entiendo mucho mejor el problema. **Estamos resolviendo la sobrecarga administrativa del dueño de una pyme subcontratista que debe ejecutar y administrar varias obras simultáneamente.**

El dueño generalmente también es capataz, supervisor y administrador. Durante el día está en terreno y, al terminar, tiene que revisar conversaciones de WhatsApp, fotografías, audios, avances, gastos y compromisos de distintas constructoras.

Ahí empieza el desorden que queremos solucionar.

## Los cuatro ejes de BedRock

### 1. Planificación desde el contrato

La pyme recibe un contrato adjudicado y se lo entrega al agente.

El agente identifica:

- Qué trabajos debe realizar.
- Cuánto debe ejecutar.
- En qué plazo.
- Cuánto le pagarán.
- Cuántos maestros necesita.
- Cuánto debería avanzar diariamente.
- Cuánto le costará ejecutar la obra.
- Qué condiciones debe cumplir para cobrar.

**Resultado:** un plan de trabajo diario, operacional y económico para cada obra.

### 2. Seguimiento diario del personal y avance

Los trabajadores siguen utilizando WhatsApp como siempre.

> 🎙️ «Hoy trabajamos con Pedro en el segundo piso, terminamos dos baños y nos faltó material para el tercero».

El agente organiza automáticamente:

- Quién trabajó.
- En qué obra trabajó.
- Qué actividad realizó.
- Cuánto avanzó.
- Qué quedó pendiente.
- Qué problemas tuvo.
- Qué fotografías respaldan el trabajo.
- Cómo se encuentra respecto a la planificación.

**Resultado:** una bitácora diaria que se construye automáticamente.

### 3. Seguimiento económico y organizacional

El agente cruza lo planificado con lo que realmente está ocurriendo.

| Indicador | Planificado | Real |
|---|---:|---:|
| Maestros | 2 | 3 |
| Avance diario | 20 m² | 15 m² |
| Costo diario | $100.000 | $150.000 |
| Costo de personal por m² | $5.000 | $10.000 |
| Avance semanal | 100 m² | 75 m² |

*Ejemplo ilustrativo.*

El agente detecta desviaciones y avisa oportunamente.

> 🤖 Esta semana estás avanzando un 25% menos de lo planificado y el costo de personal por m² se duplicó. Registraste dos jornadas con problemas de materiales. Te recomiendo revisar la disponibilidad antes de enviar más maestros.

**Resultado:** el dueño sabe cómo está funcionando su negocio mientras ejecuta las obras.

### 4. Gestión de estados de pago

Como el agente ha organizado toda la información diariamente, al llegar la fecha de corte ya dispone de:

- Avances acumulados.
- Cantidades ejecutadas.
- Evidencias fotográficas.
- Trabajos pendientes.
- Trabajos adicionales.
- Precios contractuales.
- Estados de pago anteriores.
- Retenciones y descuentos.
- Documentación faltante.

**Resultado:** el estado de pago se prepara automáticamente y el dueño solamente debe revisarlo y aprobarlo.

---

# ¿Cómo se conecta todo?

```mermaid
flowchart TD
    A["📄 Contrato adjudicado"] --> B["🧠 Agente BedRock"]
    B --> C["📅 Plan de trabajo diario"]
    C --> D["👷 Distribución de maestros"]
    D --> E["🏗️ Ejecución en terreno"]

    E --> F["🟢 WhatsApp"]
    F --> G["Audios · Fotos · Mensajes"]

    G --> H["🧠 Agente organiza la información"]

    H --> I["📋 Seguimiento del personal"]
    H --> J["📊 Seguimiento del avance"]
    H --> K["💰 Seguimiento económico"]
    H --> L["📁 Evidencias y documentos"]

    I --> M["Evaluación diaria"]
    J --> M
    K --> M
    L --> M

    M --> N["⚠️ Alertas y recomendaciones"]
    N --> C

    M --> O["📑 Estado de pago"]
    O --> P["💵 Seguimiento del cobro"]
```

# El verdadero problema aparece cuando tiene varias obras

Imaginemos que nuestro usuario trabaja simultáneamente para tres constructoras.

```text
                  DUEÑO DE LA PYME
                          │
                   🧠 BEDROCK
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
     OBRA 1            OBRA 2            OBRA 3
  Constructora A    Constructora B    Constructora C
        │                 │                 │
   4 maestros         2 maestros         3 maestros
   65% avance         40% avance         85% avance
   🟢 En plazo        🔴 Atrasada        🟡 Por cobrar
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
                RESUMEN CONSOLIDADO
```

El dueño recibe por WhatsApp algo como esto:

> 🤖 **Buenos días, Juan. Este es el resumen de tu empresa.**
>
> 👷 Tienes 9 trabajadores asignados en 3 obras.
>
> 🟢 **Obra 1:** Avanza según lo planificado.
>
> 🔴 **Obra 2:** Llevas dos días de atraso por falta de materiales. Confirma disponibilidad antes de enviar la cuadrilla.
>
> 🟡 **Obra 3:** Mañana vence el plazo para presentar tu estado de pago. Preparé el borrador, pero faltan dos fotografías de respaldo.
>
> 💰 **Finanzas**
> - Por cobrar: $4.500.000
> - Sueldos comprometidos: $2.300.000
> - Gastos registrados esta semana: $850.000
>
> **Tienes 3 decisiones pendientes para hoy.**

*Cifras ilustrativas.*

# Entonces, ¿qué estamos construyendo?

**Un agente que transforma las conversaciones diarias de WhatsApp en la gestión operacional, administrativa y financiera de una pyme subcontratista.**

El contrato establece lo que debería ocurrir. WhatsApp registra lo que realmente ocurre. BedRock compara ambos, organiza la información, mantiene el seguimiento y prepara los cobros.

Y para mí, esta debería ser nuestra premisa fundamental de diseño:

> **Mientras el subcontratista se dedica a construir, BedRock se dedica a administrar.**

</details>
