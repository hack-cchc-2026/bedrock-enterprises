# Katena · Del avance en terreno al estado de pago

**BedRock Enterprises · Hack 2026 CChC · Track 3, cadena de valor · 18 al 20 de diciembre de 2026**

Una pyme de cerámica debe responder tres preguntas antes del corte. ¿Cuánto instaló la cuadrilla? ¿Qué parte puede presentar a la constructora? ¿Qué respaldo conviene conseguir hoy? Katena recibe reportes por WhatsApp, los contrasta con el contrato y muestra al responsable qué decisión cambia el monto del corte.

En el [caso reproducible de Los Boldos](bot-whatsapp/tests/test_terreno.py), terminar el 202 y dejar el 204 a la mitad agrega **55 m² instalados**. El neto sigue en **CLP 420.525**. Cuando el responsable valida el respaldo del 202, sube a **CLP 623.025**. Esa diferencia de **CLP 202.500** explica por qué separamos el registro de avance, la aprobación de evidencia y la presentación del cobro.

## Qué cambia en la cadena de valor

El maestro sabe qué instaló, la pyme responde por el cobro y la constructora revisa lo presentado. **El punto de fricción está entre terminar un departamento y poder incluirlo en el corte.** En Los Boldos, pedir primero el respaldo del 202 puede habilitar CLP 202.500 hoy. Pedir el del 204 al 50 % no habilita ningún monto bajo este contrato.

| Momento | Si la pyme concilia chats y planilla al cierre | Con Katena, durante la jornada |
|---|---|---|
| El maestro reporta dos departamentos y falta de adhesivo | Quien transcribe debe separar el avance de la restricción y averiguar si queda dónde trabajar. | El parte actualiza cada lote. La aclaración distingue una falta de material de una paralización. El encargado puede gestionar la compra. |
| La oficina arma el estado de pago | Debe cruzar fotos, metrajes y cortes anteriores para evitar omisiones y dobles cobros. | Revisa qué lote está terminado sin respaldo, cuánto cambia el neto y cuál ya fue reconocido. Puede pedir la foto mientras la cuadrilla sigue en obra. |
| La constructora observa el cobro | La pyme debe reconstruir qué presentó y por qué. | Consulta el detalle guardado, registra el motivo y revisa el corte antes de volver a presentarlo por el canal acordado. |

Esta comparación describe un flujo manual de referencia. El [Ranking de Pagadores de la Bolsa de Productos, julio de 2025 a junio de 2026](https://www.ex-ante.cl/negocios/estado-incumple-pago-30-dias/) reporta **48 días promedio** para el pago de facturas en construcción e ingeniería. Ese indicador comienza con la factura. Para evaluar la etapa previa que aborda Katena, el [piloto](#cómo-evaluar-un-piloto) mide minutos hasta un borrador correcto y monto pendiente por falta de respaldo.

> Las obras, personas y transacciones de ejemplo son ficticias. Los CLP 202.500 son neto adicional que se puede presentar bajo los supuestos del ejemplo. El ahorro de tiempo y el efecto en caja en obras chilenas quedan por medir.

## Guía de evaluación

| Criterio de la [rúbrica](rubrica.md) | Qué comprobar | Evidencia |
|---|---|---|
| Avance · 30 % | Del repositorio inicial al flujo que procesa el parte, revisa evidencia y registra la presentación. | [Hitos por jornada](#avance-de-la-hackathon-y-trazabilidad) · [16 pasos y 141 pruebas](#verificación-reproducible) |
| Pertinencia · 25 % | Explicar por qué 55 m² instalados dejan el neto intacto y qué gestión lo cambia. | [Cálculo por lote](#reconstrucción-de-parque-los-boldos) · [Estudios y límites](#evidencia-científica) |
| Decisiones técnicas · 25 % | Identificar dónde podría equivocarse la IA, qué bloquea el servidor y qué decide el responsable. | [Ideas que rechazamos](#ideas-que-rechazamos) · [Arquitectura](#por-qué-esta-separación) · [Agente](#cómo-decide-el-agente) · [Cuadrillas](#decisiones-entre-obras) · [Interfaz](#decisiones-de-frontend) |
| Valor de uso · 20 % | Pedir respaldo, corregir un parte y distinguir aprobación interna, presentación y pago. | [Guía por rol](#cómo-usarlo-en-obra) · [Cinco preguntas de operación](#operación-y-responsabilidad) |

## Cómo usarlo en obra

1. **Maestro.** Escribe al bot «En Los Boldos terminamos el 202 y dejamos el 204 a la mitad. Falta adhesivo». Informa el porcentaje total alcanzado. Lee la respuesta y verifica obra, departamento y porcentaje. Si recibes opciones, responde con el número que describe lo ocurrido. El rojo indica gravedad. Si ninguna encaja, explica qué pasó.
2. **Responsable de la pyme.** En **Obras → Parque Los Boldos → 202**, elige **Pedir foto**. El maestro puede adjuntar la imagen indicando obra y departamento. Ábrela, verifica que corresponde al lote y revisa la terminación. Si basta para el contrato, pulsa **Ya lo revisé → Vi la foto y está bien**. Para una revisión por otra vía, registra la referencia. Si hay dudas, deja el lote pendiente.
3. **Si hubo un error.** Para corregir un parte de un solo lote, el autor puede escribir «Me equivoqué, era el 204» si aún es su último reporte y sigue sin respaldo. Desde la ficha, el responsable puede usar **Quitar el respaldo** si corresponde, abrir **Corregir el avance**, guardar el porcentaje correcto y comprobar el historial y el neto. Si el lote está incluido en un corte fijo, revisa primero el estado del cobro con la oficina.
4. **Antes del corte.** En **Cobros**, abre la obra, coteja incluidos, excluidos, anticipo y retención. Usa **Aprobar este cobro** para fijar el detalle. Presenta el documento a la constructora por el canal habitual y solo entonces marca **Ya lo presenté**. Si lo devuelven, elige **Me hicieron una observación** y anota el motivo. Registra aprobación externa, factura y pago cuando ocurran.

## Demo local

En macOS o Linux con Python 3.12, desde un clon limpio, sin claves de proveedores. El panel compilado viene en el repositorio.

```bash
git clone -b main https://github.com/hack-cchc-2026/bedrock-enterprises.git
cd bedrock-enterprises
git switch --detach f0499e98d090c2aa974b504838016d3efe9eda20
cd bot-whatsapp
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-nube.txt
MODO_DEMO=1 TRANSCRIPCION=off ANTHROPIC_API_KEY="" python -m uvicorn app.main:app --port 8000
```

En Windows, desde `bot-whatsapp`, también se puede usar el iniciador que instala las dependencias completas.

```powershell
$env:MODO_DEMO="1"
$env:TRANSCRIPCION="off"
$env:ANTHROPIC_API_KEY=""
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

Abre el enlace firmado de la consola antes de 30 minutos y entra en **Demo** (`/panel/demo`). Usa una base exclusiva de demostración. Con **Mayús + R** se restablecen los ejemplos. Pulsa **→** una vez por paso y espera a que termine cada acción. Para reproducir las cifras, reserva los atajos **1–4** y las aprobaciones manuales para otro recorrido.

| Pasos del [guion](bot-whatsapp/app/panel/demo_dia.json) | Qué mostrar y cómo interpretar el resultado |
|---|---|
| 1–3 · Restricción, parte y consulta | En Los Aromos sigue cerrado el 203. En Los Boldos, 202 al 100 % y 204 al 50 %. El neto sigue en **CLP 420.525**. |
| 4–6 · Compra, resolución y reenvío | En **Gastos** el total pasa de CLP 549.310 a **591.250**. Al reenviar la boleta de CLP 41.940, las repetidas pasan de una a dos y el gasto se mantiene. |
| 7–9 · Lote anterior y mensaje ambiguo | El 102 ya fue reconocido. «El baño quedó en 30%» deja el 301 en cero. Solo al aclarar «El del 301» queda al 30 %. |
| 10–11 · Foto y revisión | Detente después de la foto. El 202 aún espera respaldo. Avanza una vez para simular la revisión del dueño. El neto de Los Boldos sube a **CLP 623.025**. |
| 12–13 · Edificio Central | En **Cobros → Edificio Central** se pasa de **Aprobado por ti** a **Presentado a la constructora** por **CLP 936.000**. Es otra obra. |
| 14–16 · Término del 204 y cierre | El 204 al 100 % conserva el neto anterior hasta su revisión. Con ambos lotes respaldados, Los Boldos llega a **CLP 836.775**. El último paso genera el cierre del día. |

La [simulación](bot-whatsapp/app/panel/simular.py) sustituye la entrada de WhatsApp, las lecturas remotas y algunas acciones del responsable. Así se puede repetir la misma jornada sin consumir saldo y aislar fallos de cálculo o de transición. Para explorar fuera del guion, reinicia y usa **1** para una buena noticia, **2** para su foto, **3** para una mala noticia y **4** para una duda. Los mensajes propios requieren [configurar WhatsApp](bot-whatsapp/README.md).

## Ideas que rechazamos

Ordenamos estas cinco alternativas por su cercanía al problema de Katena. El criterio para compararlas es el mismo en los cinco casos. **¿Puede el dueño de la pyme saber qué gestión hacer hoy y cuánto cambiaría el monto que puede presentar en el próximo corte?**

1. **Generar pautas de inspección por recinto a partir de planos PDF.** La idea es convertir el plano en una lista de verificaciones y registrar hallazgos por recinto. **La descartamos porque exige preparar y mantener criterios de inspección para cada partida antes de usarla en obra.** Ubicar el baño en el plano es el primer paso. La pauta también requiere definir cómo comprobar la terminación de la cerámica. Para preparar el estado de pago, Katena parte de los departamentos y metrajes pactados y deja la revisión del respaldo a cargo del responsable.

2. **Verificar el avance con fotografías geolocalizadas.** La fecha y la ubicación ayudan a comprobar el origen de una imagen. **La principal debilidad es que la ubicación no determina qué superficie admite el contrato.** En un edificio, dos departamentos de pisos distintos pueden compartir las mismas coordenadas horizontales. Por eso vinculamos cada foto con una obra y un departamento, y comprobamos también si ese lote ya fue reconocido en un corte anterior.

3. **Coordinar por WhatsApp el cierre diario y el trabajo de mañana.** El encargado recoge avances, detecta bloqueos y busca una tarea alternativa para la cuadrilla. **La descartamos como prioridad única porque una tarea puede estar terminada para el capataz y seguir pendiente para quien prepara el cobro.** En Los Boldos, el 202 ya no necesita instaladores. Sí necesita que el responsable revise la evidencia. Esa gestión permite presentar [CLP 202.500 adicionales](#reconstrucción-de-parque-los-boldos).

4. **Simular refuerzos de cuadrilla para recuperar atrasos.** La propuesta compara cuánto cuesta sumar personas y cuántos días se recuperan. **Su mayor limitación para una pyme con varias obras es que una mejora local puede perjudicar otra entrega.** Si el refuerzo sale de una obra que llega justo a tiempo, el traslado puede generar una multa allí. Por eso [simulamos ambas obras](#decisiones-entre-obras) y descartamos el traslado si crea o agrava el atraso de origen.

5. **Anticipar faltantes de caja a partir de las fechas de pago.** La idea es proyectar ingresos y egresos para decidir cuándo buscar financiamiento. **La descartamos como punto de partida porque un calendario de pagos puede dejar fuera el trabajo ejecutado que aún no se ha podido presentar.** Si falta el respaldo del 202, cambiar la fecha prevista de ingreso no resuelve el problema. Katena muestra primero qué evidencia falta y separa el monto listo para presentar del que ya se presentó y del que efectivamente se pagó.

## Evidencia científica

Cada referencia enlaza al trabajo original. La última columna distingue qué decisión apoya y hasta dónde se puede extrapolar.

| Estudio y contexto | Hallazgo relevante | Aplicación y límite en Katena |
|---|---|---|
| [Bolton et al. (2022), *Late Payment to Subcontractors in the Construction Industry*](https://doi.org/10.1061/%28ASCE%29LA.1943-4170.0000552) | En un caso británico con 355 pagos de 30 proyectos, hubo atraso en el 46 % de los pagos y en el 77 % de los proyectos. Una encuesta complementaria incluyó 21 subcontratistas. | Registramos por separado retención, presentación y pago. Un proyecto con varios pagos cuenta una sola vez en el segundo indicador. Esas tasas no estiman la mora chilena ni la fracción atribuible a falta de respaldo. |
| [Alarcón, Diethelm, Rojo y Calderón (2008), *Assessing the impacts of implementing lean construction*](https://doi.org/10.4067/S0718-50732008000100003) | La experiencia en más de cien proyectos durante cinco años analiza variabilidad, barreras de implementación y prácticas de Last Planner. | Hacemos visibles restricciones, responsables y problemas abiertos junto al avance. Implementar el ciclo completo de compromisos semanales requeriría registrar el plan y sus incumplimientos. |
| [González, Alarcón y Mundaca (2008), *Investigating the relationship between planning reliability and project performance*](https://doi.org/10.1080/09537280802059023) | En un proyecto de viviendas se observaron asociaciones positivas entre confiabilidad de planificación y desempeño a nivel de actividad y proyecto. | Separamos meta, rendimiento declarado y ritmo observado. Los m² instalados miden producción física. Calcular PPC exigiría dividir compromisos cumplidos por compromisos planificados. La asociación del estudio no calibra nuestras alertas. |
| [Ramokgopa, Smallwood y Allen (2023), EC³, aplicaciones móviles en obra](https://doi.org/10.35490/ec3.2023.323) | En una muestra intencional de 40 participantes de Sudáfrica, los grupos de mensajería encabezaron los canales de comunicación entre disciplinas. | Elegimos WhatsApp para recibir partes y un panel para conciliarlos. El estudio motiva probar un canal familiar. La adopción local y el uso individual del bot requieren evaluación propia. |
| [Rehman, Shafiq y Ullah (2022), revisión sistemática de monitoreo visual](https://doi.org/10.3390/buildings12071037) | La revisión de 2011–2021 distingue adquisición, recuperación de información, estimación del avance y visualización. Identifica intervención humana y dificultades para integrar etapas. | Vinculamos la foto al lote, mostramos su procedencia y pedimos validación. La imagen por sí sola no certifica metraje, calidad ni aceptación contractual. |
| [Tezel, Koskela y Tzortzopoulos (2016), síntesis sobre gestión visual en producción](https://doi.org/10.1108/JMTM-08-2015-0071) | La revisión organiza funciones de comunicación visual en el lugar de trabajo y señala límites en la evidencia sobre sus beneficios. | Ubicamos estado y acción en el departamento al que pertenecen. La ventaja de la fachada frente a una tabla es una hipótesis de usabilidad medible. |

## Arquitectura y control de errores

```mermaid
flowchart LR
    M[Maestro] --> WA[WhatsApp Cloud API]
    WA --> W[Webhook FastAPI]
    W --> I[Identidad y deduplicación]
    I --> T[Texto, transcripción o documento]
    T --> L[Extracción estructurada]
    L --> S[Segunda lectura: anotar o preguntar]
    S -->|falta algo| WA
    S --> V[Validación de obra y lote]
    V --> DB[(SQLite)]
    DB --> E[Motor de días y utilidad]
    E --> O[Optimizador entre obras]
    O --> WA
    T --> F[Archivos de evidencia]
    F --> DB
    DB --> D[Resumen y reglas de negocio]
    D --> Q[Consultas y vigía]
    Q --> WA
    D --> P[API del panel]
    P --> R[React]
    R --> A[Acciones del responsable]
    A --> DB
```

El diagrama resume el flujo de datos. SQLite conserva referencias a archivos. Las consultas leen vistas autorizadas y las modificaciones pasan por operaciones específicas. El [diagrama de secuencia del equipo](docs/Katena_flujo_completo.excalidraw) amplía el recorrido.

### Por qué esta separación

En tres jornadas, la prioridad fue poder seguir un parte hasta un monto verificable. Un formulario obligatorio habría simplificado la validación, pero exigiría al maestro elegir obra, lote y evento antes de explicar el problema. WhatsApp permite empezar por el relato y pedir solo lo que falta. Una conversación sola dificulta comparar varias obras y revisar descuentos. El panel concentra esa tarea en quien responde por el cobro. La adopción de este reparto se comprobará midiendo aclaraciones por parte y tiempo de conciliación.

El contrato por lotes limita el alcance a partidas con precio unitario y criterio de término común. Liquidar cada porcentaje reportado permitiría cobros parciales, pero daría valor financiero al 204 a medio instalar incluso cuando el acuerdo exige término y respaldo. Para otro régimen contractual hay que cambiar la regla de elegibilidad y ensayarla contra cortes aceptados antes de usar el resultado.

| Decisión | Razón técnica y alternativa | Coste y condición para revisarla |
|---|---|---|
| [FastAPI y tareas en el proceso](bot-whatsapp/app/main.py) | Un mismo servicio recibe el webhook y sirve JSON y recursos estáticos. Registrar la entrada antes de programar el trabajo evita esperar a Claude para responder a Meta. Separar servicios añadiría contratos de red y despliegues durante la hackathon. | Un proceso puede caer después de marcar el mensaje como visto. El acuse HTTP no garantiza procesamiento completo. Para recuperación automática harían falta trabajos persistentes, reintentos idempotentes y reconciliación de pendientes. |
| [SQLite con claves foráneas](bot-whatsapp/app/db.py) y [tablas del panel](bot-whatsapp/app/panel/base.py) | Una clave compuesta identifica el departamento dentro de su obra. Guardar el plan como JSON conserva sus condiciones y las filas de lotes permiten actualizar avances sin reescribir todo el plan. Las transacciones agrupan cambios relacionados. | Hay un escritor simultáneo. El plan y sus proyecciones deben mantenerse coherentes. Medir esperas de escritura y errores de bloqueo antes de migrar a PostgreSQL. Varias réplicas también exigirían almacenamiento compartido de adjuntos. |
| [Whisper local o API](bot-whatsapp/app/transcriptor.py) | Convertir voz a texto permite la misma validación de referencias que un mensaje escrito. La ejecución local con faster-whisper evita enviar el audio al transcriptor externo. El [contenedor](Dockerfile) usa Groq para evitar alojar el modelo. | Local consume memoria y CPU. Remoto agrega latencia, coste y tratamiento externo de datos. Un número mal transcrito puede coincidir con otro lote válido. |
| [Claude y esquemas tipados](bot-whatsapp/app/terreno.py) | Un modelo interpreta lenguaje de obra y entrega una propuesta estructurada. Pydantic restringe tipos, campos y rangos. Las reglas de la demo son una referencia reproducible para frases acotadas. | Un JSON válido puede ser semánticamente incorrecto. Conservamos el original para corregirlo. Un modelo generativo no decide descuentos ni autoriza respaldos. |
| [Consultas con herramientas](bot-whatsapp/app/panel/consultas.py) | El servidor determina el rol por teléfono y asignación, ofrece funciones de lectura y limita el bucle a cuatro vueltas. Contrato, cobros y gastos son herramientas del responsable. Se evita dar al modelo acceso SQL libre. | La redacción puede omitir o alterar una cifra. La vista calculada y el detalle de lotes permiten cotejarla. Quien reportó hoy tampoco acredita asistencia. |
| [Vigía](bot-whatsapp/app/panel/vigia.py) y [Web Push](bot-whatsapp/app/panel/push.py) | Separar avisos programados de cambios entrantes permite avisar de un corte aunque nadie escriba. El vigía opera entre las 08 y las 22 h de Chile, avisa del corte de mañana, del atraso, de bloqueos desde las 17 h si mañana es hábil y del cierre desde las 18 h. | Se inserta una clave única antes del envío. Esto reduce repeticiones, pero un fallo posterior puede dejar el aviso sin entregar. WhatsApp requiere `VIGIA=1` y conversación reciente. Push requiere permiso y suscripción. |

### Cómo decide el agente

El modelo propone una interpretación y puede pedir una aclaración. El servidor valida los datos y calcula el efecto. El responsable autoriza el respaldo y el cobro.

1. **Clasifica.** Avance, problema, compra, consulta o conversación. Un mensaje puede traer un avance y una compra a la vez.
2. **Lee** con un esquema tipado. Un plan («mañana terminamos el 203»), una negación, una pregunta o una noticia personal no son avance ni ausencia.
3. **Calcula el efecto sin anotar.** El [motor](bot-whatsapp/app/motor.py) dice cuántos días movería la obra.
4. **Relee antes de anotar.** [Otro llamado](bot-whatsapp/app/panel/revalidar.py) compara lo que dijo el maestro, lo que se entendió, el efecto y los departamentos disponibles. Elige anotar, anotar y preguntar, o solo preguntar. La pregunta la redacta según el caso. Si alguien dice «no tenemos dónde trabajar» y queda un departamento libre, pregunta por ese departamento.
5. **El código tiene la última palabra.** No se anota un departamento que no existe aunque la IA diga que sí. La segunda lectura no recibe montos, así que no puede contárselos a un maestro. Después de dos preguntas sin aclarar, le pide al dueño que llame. Cuando la respuesta se puede elegir, la pregunta trae opciones numeradas y destaca la que más atrasaría la obra.

**Por qué volver a preguntar.** «Falta pegamento» admite dos respuestas con efectos distintos. Si la cuadrilla puede seguir en otro frente, descontar una jornada completa exageraría el atraso. Si está parada, ignorarlo ocultaría un costo. Una segunda lectura añade latencia y puede repetir el error de la primera. Por eso se conserva el texto y se pide al maestro el dato faltante. Las [opciones numeradas](bot-whatsapp/app/panel/revalidar.py) reducen lo que debe escribir. Se destaca una sola opción si se identificó una única más grave. Ese énfasis podría sesgar la elección. Las [pruebas](bot-whatsapp/tests/test_avisos.py) verifican la respuesta «2», el estado de los lotes y filtros de montos y departamentos. En terreno conviene medir correcciones posteriores con y sin destacado.

**Corrección con rastro.** «Me equivoqué, era el 204» devuelve el 202 a como estaba y anota el 204, en un solo paso o ninguno. Solo vale sobre el último reporte de esa misma persona y si nadie revisó el respaldo. El mensaje original y los dos cambios quedan en la bitácora.

**Respaldo comprobable.** El panel no deja aprobar «vi la foto» si no hay una foto guardada que se pueda abrir. Si el dueño revisó por otra vía, debe escribir cuál: número de acta, folio o quién lo vio en terreno.

**Si la IA se cae.** El sistema guarda el mensaje pendiente e intenta avisar al remitente y al responsable autorizado. El [vigía](bot-whatsapp/app/panel/vigia.py) consulta hasta cinco pendientes de las últimas 12 horas por ciclo y se detiene si persiste el fallo. Esto limita llamadas durante una caída. Si se supera la ventana, la oficina debe conciliar los mensajes pendientes antes del corte.

### Evaluación del agente

La [evaluación](bot-whatsapp/app/evaluar_completo.py) envía cada mensaje por el sistema completo, sobre una copia limpia de la obra, y compara **lo que quedó en la base** con lo esperado. Hay dos juegos de 50 mensajes, escritos antes de corregir el agente. El de [ajuste](bot-whatsapp/evaluacion/mensajes_ajuste.json) sirvió para encontrar fallas. El [cerrado](bot-whatsapp/evaluacion/mensajes_cerrados.json) se reserva para medir una sola vez.

| Resultados históricos del equipo con `claude-sonnet-5-5` | Aciertos | Datos falsos anotados | Preguntas innecesarias | Mediana |
|---|---:|---:|---:|---:|
| Juego de ajuste, antes de corregir | 43 de 50 | 2 | 4 de 20 | 3,8 s |
| Juego de ajuste, después de corregir | 50 de 50 | 0 | 0 de 20 | 3,7 s |
| Juego cerrado | pendiente | pendiente | pendiente | pendiente |

El 50 de 50 no estima el desempeño futuro, porque las correcciones se hicieron mirando esos mensajes. Como piso, no hacer nada acierta 24 de 50: en muchos casos lo correcto es no anotar. Los mensajes los redactó un asistente de IA imitando el habla de obra. Falta repetir la medición con mensajes de maestros reales y con audio.

```bash
cd bot-whatsapp && python -m app.evaluar_completo evaluacion/mensajes_cerrados.json
```

### Qué puede cambiar el sistema

1. **Identidad.** [El webhook](bot-whatsapp/app/whatsapp.py) verifica HMAC-SHA256 cuando se configura `WHATSAPP_APP_SECRET`. Sin secreto se omite la comprobación de firma y el flujo de terreno restringe el procesamiento. En operación hay que configurar también el número receptor y limitar remitentes. El ID de Meta evita volver a procesar el mismo evento.
2. **Asignación y validación.** [`obras.py`](bot-whatsapp/app/obras.py) exige un plan autorizado. Con varias obras se requiere una referencia inequívoca. Cada lectura admite hasta 40 avances con porcentajes enteros de 0 a 100. Un departamento repetido, ausente del texto, ajeno al contrato o ya reconocido invalida el conjunto. Un parte claro puede registrar solo una incidencia.
3. **Escritura atómica.** `aplicar` usa `BEGIN IMMEDIATE`, comprueba el reporte y valida todos sus lotes antes de modificarlos. Si falla la validación, guarda el motivo sin aplicar un subconjunto. Si otro ID repite el mismo porcentaje acumulado, el incremento físico es cero. Las dos defensas cubren reintentos de transporte y repeticiones de contenido.
4. **Corrección.** Un maestro puede bajar un porcentaje, o cambiar el departamento, si expresa una corrección, es autor del último reporte aceptado para ese lote y todavía no hay respaldo. El responsable puede [corregir desde el panel](bot-whatsapp/app/panel/acciones.py) dejando valor previo, nuevo, autor e incremento en bitácora. Debe retirar antes un respaldo activo. Los lotes anteriores o congelados quedan protegidos en el panel.
5. **Evidencia.** Una foto puede asociarse por obra y departamento o, si falta el número, por el último pedido de foto de menos de 24 h. Ante varias obras candidatas se solicita aclaración. Validar requiere el 100 % y una foto guardada, o una referencia escrita si se revisó por otra vía. El vínculo contextual requiere revisión humana porque una respuesta tardía puede corresponder a otro pedido.
6. **Gastos.** El [extractor](bot-whatsapp/app/extractor.py) distingue documentos y compras dictadas o escritas. En [`datos.boletas`](bot-whatsapp/app/panel/datos.py), la primera boleta visible por RUT normalizado y folio sin ceros iniciales cuenta en el total. Las repetidas siguen visibles. Si falta parte de la clave no se deduplica por ese criterio. El tipo documental queda fuera de la clave, por lo que dos documentos distintos podrían coincidir. Las compras sin obra se muestran aparte y forman parte del total general.

### Qué significa aprobar

```text
por_preparar → preparado → presentado → aprobado → facturado → pagado
                               ↓    ↑
                              observado
```

**Preparado** registra la aprobación del dueño. **Aprobado** registra la conformidad externa declarada por el usuario. El servidor guarda el detalle del corte, comprueba el neto recibido y devuelve HTTP 409 ante un importe desactualizado. Una observación exige nota y habilita revisar el caso, volver a preparar o registrar una nueva presentación. Deshacer una transición comprueba el paso anterior en el historial.

El [contrato versionado](bot-whatsapp/app/panel/contrato.py) conserva condiciones y motivo. Si ya existe un cobro del corte, bloquea cambios de precio y descuentos. La comparación de neto ocurre antes de la transacción de escritura y dos composiciones distintas pueden sumar lo mismo. Para edición concurrente estricta convendría verificar una versión del detalle dentro de la transacción. La presentación a la constructora, la facturación fiscal y la transferencia bancaria siguen fuera de Katena.

## Avance y liquidación

El [motor de obra](bot-whatsapp/app/obras.py) usa `Decimal` para importar superficies con hasta dos decimales. Después trabaja con enteros en centésimas de m² y pesos chilenos. Así el resultado se puede reconstruir desde el contrato sin depender de la representación binaria de fracciones decimales. Los importes siguientes son estimaciones **sin IVA**.

Sea $a_i$ el área del lote en centésimas, $p_i$ su porcentaje entero acumulado y $R(x)=\lfloor(x+50)/100\rfloor$ para enteros no negativos. Definimos el instalado $I_i$, el incremento de un parte y el avance global como

$$
I_i=R(a_i p_i),\qquad
\Delta I_i=I_i^{\mathrm{nuevo}}-I_i^{\mathrm{previo}},\qquad
A=100\frac{\sum_i I_i}{\sum_i a_i}.
$$

El área pondera el avance. Si se termina un lote de 36 m² y queda pendiente otro de 38,76 m², el promedio simple marca 50 % y el físico es **48,15 %**. Usar diferencias de acumulados hace que los incrementos sucesivos se cancelen salvo los extremos. El error de redondeo de cada estado es como máximo 0,005 m² por lote, independiente del número de mensajes. Es una cota aritmética que no incorpora errores de medición en terreno.

Sea $S$ la suma de áreas completas respaldadas del corte vigente en centésimas. Los departamentos ya reconocidos aportan al avance físico y quedan fuera de $S$. Con precio $P$ en CLP/m², saldo de anticipo $H$, devolución $d$ y retención $r$ en puntos porcentuales, calculamos

$$
B=R(SP),\quad D=\min(H,R(Bd)),\quad T=\min(B-D,R(Br)),\quad N=B-D-T.
$$

El plan exige $d+r\leq100$. Los topes garantizan $0\leq N\leq B$ incluso si los redondeos separados de ambos descuentos consumen un peso adicional. Se redondea el bruto agregado una vez. Redondear cada departamento por separado podría cambiar el total.

### Reconstrucción de Parque Los Boldos

El [plan de ejemplo](bot-whatsapp/ejemplos/boldos.json) tiene 12 departamentos, 446,28 m², precio CLP 7.500/m², devolución del 20 %, retención del 5 % y saldo de anticipo de CLP 446.280. La [prueba del corte](bot-whatsapp/tests/test_terreno.py) recorre estos estados.

| Evento | Instalado m² | Presentable m² | Bruto CLP | Devolución CLP | Retención CLP | Neto CLP |
|---|---:|---:|---:|---:|---:|---:|
| Inicio con 148,76 m² anteriores y 201 y 203 respaldados | 223,52 | 74,76 | 560.700 | 112.140 | 28.035 | 420.525 |
| 202 al 100 % y 204 al 50 % | 278,52 | 74,76 | 560.700 | 112.140 | 28.035 | 420.525 |
| Repetición del parte o intento de sumar el 102 anterior | 278,52 | 74,76 | 560.700 | 112.140 | 28.035 | 420.525 |
| Responsable valida 202 | 278,52 | 110,76 | 830.700 | 166.140 | 41.535 | 623.025 |

El 204 aporta $38\times0{,}5=19$ m² físicos. Su respaldo se rechaza mientras esté incompleto. El 202 permite presentar $36\times7.500\times0{,}75=202.500$ CLP en este tramo del contrato. La regla general para el valor marginal es $N(S+a_i)-N(S)$. Al agotarse el anticipo cambia la pendiente, por lo que sumar valores marginales calculados sobre una misma base puede dar un total incorrecto. Para varios respaldos pendientes el panel recalcula la diferencia conjunta.

[`datos.ver`](bot-whatsapp/app/panel/datos.py) obtiene el neto de `obras.resumen`, calcula escenarios con `liquidar` y descuenta, con piso cero, el neto del corte ya presentado al mostrar lo que queda listo. Las dos implementaciones del redondeo deben permanecer alineadas. **Listo**, **en espera** y **pagado** responden a preguntas de caja diferentes.

## Ritmo y plazo

La [ficha de obra](bot-whatsapp/app/panel/datos.py) separa cuatro magnitudes. La zona horaria es `America/Santiago`. Para la meta simple, un día hábil equivale a lunes a viernes, sin ajuste por feriados.

| Pregunta | Cálculo implementado | Interpretación |
|---|---|---|
| ¿Dónde deberíamos estar? | Porcentaje de días calendario transcurridos entre inicio y término, acotado a 0–100, con duración mínima de un día. | Referencia lineal transparente. Puede penalizar arranques lentos previstos en una curva S. |
| ¿Qué ritmo necesitamos? | m² faltantes divididos por los días hábiles desde hoy hasta el término inclusive, con denominador mínimo uno. | Al vencer el plazo muestra el saldo exigible en una jornada. La factibilidad depende de la capacidad real. |
| ¿Qué espera el dueño? | Suma de rendimientos diarios por integrante. Los valores sin registrar aportan cero. | Escenario de capacidad aditiva. Un frente bloqueado o tareas compartidas rompen ese supuesto. |
| ¿Qué ritmo observamos? | Instalado acumulado dividido por días hábiles desde el inicio. Hoy se incluye si ya hay incremento neto positivo. El motor incorpora el calendario configurado. | Incluye paradas. La falta de registro y la falta de producción pueden verse iguales. El instalado inicial también entra en el numerador. |

La diferencia en puntos porcentuales entre avance y referencia, ambos redondeados a un decimal, determina el color y el texto. Desde +5 se muestra **adelantada**, entre −5 y +5 con extremos excluidos **en plazo**, desde −15 hasta −5 inclusive **atención**, y por debajo de −15 **atrasada**. Son umbrales operativos pendientes de validación con datos de obra.

### Cómo ajustamos la capacidad con lo observado

El [motor de estimación](bot-whatsapp/app/motor.py) es una simulación determinista por días. [La capa del panel](bot-whatsapp/app/panel/estimacion.py) reúne contrato, saldos, boletas y eventos antes de invocarlo. Separar el cálculo puro del acceso a datos permite comparar escenarios con idénticas entradas y probar casos de resultado conocido. [Martínez, *Methodology for Conducting Discrete-Event Simulation Studies in Construction Engineering and Management*](https://doi.org/10.1061/%28ASCE%29CO.1943-7862.0000087) discute cómo adecuar el rigor de una simulación a su finalidad. Aquí se busca explicar qué cambia al modificar un supuesto. Para estimar probabilidades de atraso harían falta distribuciones calibradas y dependencias entre eventos.

Sea $H$ el instalado acumulado, $D$ las jornadas contabilizadas y $C$ la capacidad histórica en m², sumando rendimientos de los presentes cuando hubo frente disponible o avance registrado. El último día incluido es hoy si hubo incremento neto positivo, o ayer en otro caso. Con $C>0$ y $H>0$ se usa

$$
q=H/C,\qquad f=\operatorname{clip}_{[0.1,2]}\left(\frac{5+Dq}{5+D}\right),\qquad
v_t=f\sum_{j\in\mathrm{presentes}(t)}v_j.
$$

Si falta capacidad o producción positiva, el factor queda en uno. Con producción observada, la expresión contrae la razón medida hacia uno. El supuesto del dueño pesa $5/(5+D)$ y la razón medida pesa $D/(5+D)$. Cinco jornadas equivalentes moderan el efecto de series cortas. El peso y los límites 0,1 y 2 son decisiones heurísticas pendientes de calibrar. Con cero avance el factor neutral puede ser optimista.

**Ejemplo comprobado en [las pruebas del motor](bot-whatsapp/tests/test_motor.py).** Dos maestros de 5 m²/día acumulan diez jornadas y dos paradas por material. La capacidad efectiva es 80 m². Con 40 m² instalados, el ritmo histórico es 4 m²/día, la razón de ejecución es 0,5 y el factor ajustado es 2/3. Con ambos presentes, la capacidad proyectada es 6,67 m²/día. Dividir por 100 m² habría atribuido también la falta de material al rendimiento de la cuadrilla.

### De un imprevisto a días y utilidad

1. El calendario admite sábados y exclusión de feriados nacionales según parámetros. Un día con avance registrado prevalece sobre el calendario. No se modelan elecciones ni feriados regionales. La meta simple de la ficha sigue usando lunes a viernes, de modo que puede diferir del calendario del simulador.
2. Cada jornada se retiran ausentes y renuncias, se incorporan refuerzos y se reparte la capacidad en orden de lotes disponibles. Falta de material o parada cierra todos los frentes. La falta de cancha afecta solo a los lotes indicados. Rehacer agrega m² al saldo. Sin fecha final, renuncia y refuerzo continúan, mientras los demás eventos abiertos se cuentan hasta hoy.
3. El motor detiene la proyección si no resuelve el saldo dentro del límite de 1.500 iteraciones diarias. El desfase contractual usa días corridos. El impacto operativo compara jornadas de trabajo. Si el término pasa de viernes a lunes, una jornada adicional equivale a tres días calendario.
4. Se compara el escenario actual con otra ejecución que retira un evento y conserva el factor. Para eventos pasados se acredita capacidad recuperable positiva sobre el saldo. Los impactos son diferencias condicionadas al resto de eventos. Dos bloqueos simultáneos pueden neutralizarse al retirar solo uno, de modo que sus impactos individuales no son aditivos ni identifican efectos causales.

La **utilidad estimada de toda la obra** es ingreso contractual sin IVA menos mano de obra, boletas computables, gastos diarios futuros, material pendiente y multa. Los jornales se pagan por presencia incluso en una parada. El pago a trato se distribuye según participación en la capacidad. La multa se redondea en CLP sobre el ingreso por la tasa por mil diaria y los días corridos positivos de atraso. El motor usa flotantes y `round` en estas proyecciones. La liquidación del corte mantiene su propia aritmética entera.

Se excluyen boletas repetidas y se advierte si una supera el ingreso contractual. Hay que conciliar gastos ya documentados con costes modelados para evitar doble imputación. El panel oculta la estimación monetaria si faltan parámetros requeridos. La referencia inicial recupera precio, fecha y multa originales, con la cuadrilla y parámetros disponibles al calcular. No reconstruye todas las condiciones históricas.

| Escenario aislado de prueba sobre 400 m² | Cambio en jornadas | Cambio en utilidad CLP | Explicación |
|---|---:|---:|---|
| Base con dos maestros a 5 m² y CLP 30.000 diarios cada uno | 40 en total | 1.600.000 en total | Ingreso de CLP 4.000.000 menos CLP 2.400.000 en jornales, sin otros costes en este caso. |
| Parada completa de cuatro jornadas | +4 | −240.000 | Se siguen pagando los dos jornales. |
| Un frente cerrado cuatro jornadas | 0 | 0 | El otro absorbe toda la producción. |
| Ausencia de un maestro cuatro jornadas | +2 | 0 | Los jornales evitados compensan los adicionales en este caso. |
| Refuerzo de 10 m²/día a CLP 80.000 diarios | −20 | −400.000 | Terminar antes reduce la utilidad en este escenario sin multa. |

**Coste computacional.** Con $E$ eventos, una ejecución base, hasta $E$ exclusiones y una parada adicional requieren hasta $E+2$ simulaciones cuando hay saldo. Para $J$ días históricos y futuros, $L$ lotes, $P$ personas y $B$ referencias de lotes bloqueados entre eventos, una cota de trabajo del núcleo es $O((E+2)J(P+L+E+B))$. La cota incluye revisar los eventos activos cada día. Conviene medir el tiempo por obra antes de introducir índices por fecha o almacenamiento de resultados intermedios.

### Decisiones entre obras

**¿Conviene mover una cuadrilla detenida?** En el [caso de prueba](bot-whatsapp/tests/test_optimizador.py), dos instaladores disponibles del 3 al 6 de marzo aportan 2 × 10 m²/día × 4 días = 80 m² en la obra atrasada. A su ritmo original de 10 m²/día, el destino ahorra ocho jornadas. El atraso baja de 14 a 4 días corridos y el origen conserva su fecha. La mejora estimada es **CLP 560.000** por diez días de multa evitados a CLP 40.000 y ocho jornadas de gasto a CLP 20.000. Si el traslado deja atrasada a la obra de origen, se descarta.

| Decisión | Alternativa y fundamento | Límite para quien decide |
|---|---|---|
| [Comparar utilidad conjunta](bot-whatsapp/app/optimizador.py) | Optimizar solo la fecha del destino puede trasladar el problema al origen. Simular ambos detecta pérdida de margen y excluye traslados que crean o agravan un atraso en origen. | Se requieren costos completos. Confirmar disponibilidad, especialidad, traslados y permisos antes de aceptar. |
| Probar personas individuales o el grupo disponible, sábados y ampliación de plazo | Enumerar 2, 3, 5 y 10 jornadas o la duración de la parada permite explicar cada escenario y repetirlo con el mismo motor en el tiempo del evento. Explorar todos los subconjuntos exigiría hasta 2ⁿ combinaciones para n personas, antes de considerar fechas. | Puede perderse una combinación mejor. El recargo del 50 % para jornales de sábado es un supuesto. Una ampliación requiere acuerdo externo. |
| [Filtrar y confirmar](bot-whatsapp/app/panel/recomendar.py) | Mostrar toda mejora positiva llenaría la lista de cambios menores. Se exige al menos el 3 % de la suma de utilidades positivas del plan, con base mínima de un peso. Se evitan asignaciones duplicadas de una persona. | Es un umbral heurístico que puede ocultar mejoras útiles en obras pequeñas. Contrastar con el costo real de movilización. Al aceptar un traslado se recalcula su vigencia y se guardan juntos la salida y el refuerzo. El dueño decide si avisa al equipo. |

## Decisiones de frontend

El [cliente React y TypeScript](bot-whatsapp/panel_web/src/main.tsx) mantiene en el navegador la navegación, la selección y los estados transitorios. El servidor decide los importes, permisos y transiciones. Esta separación permite que WhatsApp y el panel consulten el mismo estado incluso cuando el dueño usa otro dispositivo.

### De la pregunta a la pantalla

| Pantalla o componente | Decisión y fundamento | Riesgo que hay que medir |
|---|---|---|
| [En vivo](bot-whatsapp/panel_web/src/componentes/Escenario.tsx) | Cuando llega un mensaje, se marcan los departamentos de los que habla y se muestra lo que hizo el agente: qué entendió, con qué lo comparó, qué calculó y a quién avisó. Cada paso lo [anota el código que lo ejecutó](bot-whatsapp/app/panel/proceso.py), con las cifras de antes y después. El [cliente](bot-whatsapp/panel_web/src/componentes/reproductor.ts) solo regula el ritmo para que se alcance a leer. | Los pasos aparecen con hasta 1,3 s de diferencia, por lo que la pantalla puede ir detrás del servidor. Medir si el dueño distingue un mensaje anotado de uno que quedó en pregunta. |
| [Inicio](bot-whatsapp/panel_web/src/pantallas/Inicio.tsx) y [Por resolver](bot-whatsapp/panel_web/src/componentes/PorResolver.tsx) | Cada tarea muestra causa, consecuencia y acción. El servidor prioriza respaldos con corte hoy o mañana, cobro del día, atraso, problemas, bloqueos y gastos. Esta regla permite explicar por qué una tarea aparece primero. | El orden es ordinal. Un bloqueo costoso puede quedar detrás de un respaldo pequeño. Medir valor pendiente al corte y tiempo hasta la primera acción correcta. |
| [Obras](bot-whatsapp/panel_web/src/pantallas/Obras.tsx) y [ficha](bot-whatsapp/panel_web/src/pantallas/Obra.tsx) | Las miniaturas resumen varias obras. Dentro de una obra, fachada y [planta](bot-whatsapp/panel_web/src/componentes/Planta.tsx) muestran la misma colección. React Router conserva obra, departamento y vista en la URL para volver al punto de revisión. | Inferir piso quitando los dos últimos dígitos supone una convención de numeración. La planta es esquemática. Verificar orientación con obras de numeración irregular. |
| [Departamento](bot-whatsapp/panel_web/src/componentes/Departamento.tsx) y [detalle](bot-whatsapp/panel_web/src/componentes/DetalleDepartamento.tsx) | El SVG permite seleccionar un lote por número, usar teclado y exponer una etiqueta accesible. El detalle reúne estado, evidencia y corrección. Seis estados separan pendiente, ejecución, bloqueo, falta de respaldo, listo y reconocido. Un bloqueo antiguo deja de ocultar un término. | Un 100 % físico se puede confundir con autorización de cobro. Medir cuántos usuarios presentan un departamento sin revisar su respaldo. |
| [Contrato](bot-whatsapp/panel_web/src/componentes/Contrato.tsx) y [cuadrilla](bot-whatsapp/panel_web/src/componentes/Cuadrilla.tsx) | Condiciones versionadas y rendimientos editables están junto al avance. Así se puede rastrear si cambió la fecha por una expectativa del dueño o por producción observada. | Verificar que se distinga una meta manual de una estimación empírica. |
| [Estimación](bot-whatsapp/panel_web/src/componentes/Estimacion.tsx) | El formulario espera 350 ms tras un cambio completo, omite el motivo del cálculo y descarta respuestas tardías. Simular antes de guardar permite comparar días y utilidad sin escribir un imprevisto. El desglose de costes se expande a demanda. | El retardo agrupa cambios rápidos, pero no cancela el cálculo que ya recibió el servidor. Medir latencia y distinguir una simulación de un registro guardado. |
| [Cobros](bot-whatsapp/panel_web/src/pantallas/Cobros.tsx) y [detalle del corte](bot-whatsapp/panel_web/src/pantallas/Cobro.tsx) | Separar cartera y conciliación permite pasar del total a lotes incluidos, excluidos y descuentos. Para imprimir o guardar PDF, CSS elimina controles y deja fecha explícita. La respuesta a observaciones se puede copiar para revisión. | Registrar una presentación depende del usuario. Un PDF guardado puede quedar obsoleto respecto de la versión en pantalla. |
| [Gastos](bot-whatsapp/panel_web/src/pantallas/Gastos.tsx) | Los totales por obra y categoría se acompañan de boletas originales o dictados. Conservar la repetición visible permite auditar la exclusión y reasignar gastos. | Un dato ausente puede contribuir cero al agregado. Conviene revisar cobertura de montos antes de interpretar el gasto. |
| [Avisos](bot-whatsapp/panel_web/src/componentes/Avisos.tsx) y [demo](bot-whatsapp/panel_web/src/pantallas/Demo.tsx) | Las consultas se hacen solo por WhatsApp. El aviso señala cambios y la demo manda mensajes de ejemplo para ver cómo reacciona la obra. El rótulo de datos ficticios identifica el entorno. | Medir permisos de notificación rechazados y avisos que conducen a una acción útil. |

### Precisión visual y accesibilidad

- **Palmetas.** [El componente](bot-whatsapp/panel_web/src/componentes/Palmetas.tsx) colorea $k=\operatorname{round}(pK/100)$ de $K$ celdas. Para $K>0$, el error visual al leer $100k/K$ está acotado por $50/K$ puntos porcentuales. Con 40 celdas son hasta 1,25 puntos. Las celdas representan fracción, no piezas reales. El detalle numérico conserva el dato de origen. Solo se animan las celdas agregadas.
- **Escala.** El [edificio SVG](bot-whatsapp/panel_web/src/componentes/Edificio.tsx) indexa departamentos con `Map`. Para $L$ lotes y $K_i$ palmetas por lote, los elementos gráficos crecen como $O(L+\sum_i K_i)$ para una fachada regular. [`porPiso`](bot-whatsapp/panel_web/src/estados.ts) ordena $P$ pisos en $O(P\log P)$ y copia el arreglo del piso en cada inserción, lo que añade $O(\sum_j n_j^2)$ para $n_j$ departamentos por piso. Antes de ampliar a torres densas conviene medir nodos DOM y tiempo de interacción.
- **Lectura en terreno.** [Armazón](bot-whatsapp/panel_web/src/componentes/Armazon.tsx) cambia la barra superior por navegación inferior en pantallas pequeñas. Las [reglas CSS](bot-whatsapp/panel_web/src/index.css) usan DM Sans a 16 px, cifras tabulares y foco visible. [El formato local](bot-whatsapp/panel_web/src/formato.ts) usa `es-CL`, pesos enteros y hasta dos decimales de m². Esto mantiene alineadas las columnas al comparar montos.
- **Redundancia visual.** Color, icono y etiqueta comparten un [diccionario de estados](bot-whatsapp/panel_web/src/estados.ts). En móvil se oculta parte del texto SVG. El lote interactivo admite Enter y espacio, `aria-pressed` y nombre accesible. Se respeta `prefers-reduced-motion`. Quedan por verificar contraste, zoom, lector de pantalla y tamaño táctil según [WCAG 2.2](https://www.w3.org/TR/WCAG22/). Son criterios de evaluación, sin certificación de conformidad.

### Sincronización y coste computacional

[La API del cliente](bot-whatsapp/panel_web/src/api.ts) usa TanStack Query con clave por ruta, señal de cancelación y sondeo por defecto cada tres segundos. [Armazón](bot-whatsapp/panel_web/src/componentes/Armazon.tsx) consulta sesión cada 60 s e inicio cada 10 s. Se desactiva el sondeo en segundo plano y el reintento automático de consultas. El siguiente ciclo da otra oportunidad tras una caída de red. No hay garantía de escritura sin conexión.

Para $U$ pestañas activas con una consulta periódica cada $t$ segundos, la carga nominal de esa consulta es $U/t$ solicitudes por segundo. Con 30 pestañas y $t=3$, son 10 solicitudes/s. Si la llegada de un cambio es uniforme dentro del intervalo, la espera media hasta el siguiente sondeo es $t/2=1{,}5$ s, más red y procesamiento. Es un modelo de carga que excluye invalidaciones, pestañas suspendidas y otras rutas.

El [servidor](bot-whatsapp/app/panel/api.py) serializa la respuesta y calcula un ETag sobre su contenido. Con `If-None-Match` coincidente responde 304. Esto ahorra el cuerpo en tránsito, pero mantiene el cálculo de la vista, serialización y hash lineal en los bytes de respuesta. El sondeo evita gestionar conexiones persistentes. Una carga dominada por consultas sin cambios justificaría evaluar versiones por obra o eventos enviados por el servidor.

Las mutaciones cancelan lecturas, guardan una copia previa de la caché y pueden anticipar estados visuales. Si fallan, restauran la copia y muestran el error. Al finalizar, invalidan las consultas. **Deshacer** envía otra operación al servidor cuando existe una inversa. El aviso de Sonner dura ocho segundos en esos casos. El cierre de un diálogo Radix no revierte por sí mismo una escritura. Dos mutaciones solapadas pueden mostrar transitoriamente una copia antigua hasta la siguiente lectura.

[OpenAPI](bot-whatsapp/panel_web/src/tipos.ts) alimenta los tipos del cliente mediante `npm run tipos` con la API local activa. TypeScript detecta incompatibilidades al compilar si se regeneran los tipos. Vite y Tailwind generan los recursos que FastAPI sirve desde `dist/`. Empaquetarlos evita instalar Node al desplegar y obliga a reconstruirlos cuando cambia el cliente.

## Verificación reproducible

Resultados sobre [main en f0499e9](https://github.com/hack-cchc-2026/bedrock-enterprises/tree/f0499e98d090c2aa974b504838016d3efe9eda20), con Python 3.12.14 y Node 24.22.3. Ejecutar desde `bot-whatsapp`, con el entorno virtual activado y las dependencias de la demo instaladas.

```bash
python -m pip install pytest jsonschema numpy av
python -m pytest -q
(cd panel_web && npm ci && npm run build && npm run lint)
```

| Comprobación | Resultado y alcance |
|---|---|
| [Flujo](bot-whatsapp/tests/test_flujo.py), [terreno](bot-whatsapp/tests/test_terreno.py), [contrato](bot-whatsapp/tests/test_contrato.py), [cuadrilla](bot-whatsapp/tests/test_cuadrilla.py) y [motor](bot-whatsapp/tests/test_motor.py) | **141 pruebas aprobadas, 0 omitidas**, con la IA simulada. Cubren firma, reenvío, reversión, aislamiento, contrato, fechas, [imprevistos por chat](bot-whatsapp/tests/test_avisos.py), [recomendación entre obras](bot-whatsapp/tests/test_recomendar.py), [correcciones y compras escritas](bot-whatsapp/tests/test_mensajes.py), [permisos](bot-whatsapp/tests/test_acceso.py) y [proceso en vivo](bot-whatsapp/tests/test_proceso.py). La prueba de Web Push se ejecutó con `pywebpush` y transporte simulado. |
| [Demo sin red](bot-whatsapp/tests/test_sin_red.py) | Los 16 pasos corren sin claves y la prueba falla si algo intenta salir a internet. |
| Demo por HTTP en proceso | **16 de 16 pasos** recorridos con `TestClient`. Se verificaron los netos de Los Boldos, la aclaración del 301, la boleta repetida y la transición de Central. El guion prueba integración de la aplicación con datos simulados. |
| Compilación y análisis estático | `tsc -b`, Vite y Oxlint terminaron correctamente. La compilación limpia produjo 473,81 kB de JS y 36,83 kB de CSS, equivalentes a 146,11 y 8,30 kB con gzip, sin fuentes. El resultado difiere del `dist` versionado en fuentes y archivos generados. Oxlint emitió seis advertencias, cinco sobre exportaciones de componentes y una sobre actualización de estado en un efecto de Estimación. El Dockerfile copia el `dist` versionado. Comprobar la versión que se va a mostrar en el navegador antes de la demo. |
| Comprobación aritmética adicional | En 1.212 combinaciones de lote y porcentaje entero, 924 fueron exactas y el máximo error absoluto fue 0,0048 m². Se verificaron 44.629 entradas de superficie para la función de liquidación de Los Boldos. |

<details>
<summary>Repetir el recorrido por API sin credenciales en una base temporal</summary>

Desde `bot-whatsapp`, ejecutar este bloque en Bash. La consola puede mostrar el enlace temporal de acceso. Evita publicar el registro completo.

```bash
python - <<'PY'
import os, tempfile
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(MODO_DEMO="1", TRANSCRIPCION="off", ANTHROPIC_API_KEY="",
                      DB_PATH=f"{tmp}/db", ARCHIVOS_DIR=f"{tmp}/archivos", VIGIA="0")
    from fastapi.testclient import TestClient
    from app.main import app
    from app.panel import acceso, demo
    with TestClient(app) as c:
        c.get(acceso.enlace(demo.QUIEN["juan"], "http://testserver")).raise_for_status()
        ruta = "/panel/api/demo/dia"
        netos = [420525] * 10 + [623025] * 4 + [836775] * 2
        for i, neto in enumerate(netos):
            assert c.get(ruta).json()["siguiente"]["n"] == i + 1
            c.post(ruta, headers={"X-Panel": "1"}).raise_for_status()
            paso = i + 1
            obra = c.get("/panel/api/obras/boldos").json()
            assert obra["cobro"]["neto"] == neto, paso
            lotes = {d["lote"]: d for d in obra["departamentos"]}
            assert lotes["301"]["pct"] == (0 if paso < 9 else 30), paso
            if paso == 2:
                assert (lotes["202"]["pct"], lotes["204"]["pct"]) == (100, 50)
            if paso in (3, 4, 6):
                gastos = c.get("/panel/api/gastos").json()
                assert gastos["total"] == (549310 if paso == 3 else 591250)
                assert gastos["repetidas"] == (2 if paso == 6 else 1)
            if paso in (12, 13):
                central = c.get("/panel/api/cobros/central").json()
                assert central["estado"] == ("preparado" if paso == 12 else "presentado")
        assert c.get(ruta).json()["siguiente"] is None
        cobro = c.get("/panel/api/cobros/central").json()
        assert cobro["estado"] == "presentado"
        assert cobro["neto"] == 936000
        print("16/16 pasos verificados")
PY
```

</details>

<details>
<summary>Repetir el barrido de redondeo y liquidación</summary>

La primera parte mide el error en diezmilésimas de m². La segunda prueba todos los enteros del intervalo de superficie del plan, incluidos valores que no corresponden a una combinación de lotes completos. La monotonía comprobada es específica de este precio y estos descuentos.

```bash
python - <<'PY'
from collections import Counter
from pathlib import Path
from app.obras import Plan, _instalado
from app.panel.datos import liquidar

p = Plan.model_validate_json(Path("ejemplos/boldos.json").read_text())
areas = [int(a * 100) for a in p.superficies.values()]
errores = Counter(100 * _instalado(a, q) - a*q for a in areas for q in range(101))
print(sum(errores.values()), min(errores), max(errores), errores[0])
previo = 0
for s in range(sum(areas) + 1):
    b, d, r, n = liquidar(s, p)
    assert 0 <= n <= b and n + d + r == b and d <= p.saldo_anticipo
    assert n >= previo
    previo = n
print(s + 1)
PY
```

Salida esperada de las dos líneas de diagnóstico.

```text
1212 -48 48 924
44629
```

</details>

Estos ensayos dejan pendientes la entrega de Push, la precisión de Whisper, el juego cerrado de la evaluación del agente, la interacción en navegadores y las pruebas de concurrencia. La proporción de pruebas aprobadas no estima la probabilidad de acierto en obra.

## Cómo evaluar un piloto

**Protocolo propuesto.** La unidad financiera es la combinación de obra y corte. La unidad de extracción es el par mensaje y departamento. La unidad de evaluación de interfaz es una tarea por participante. Contar cada mensaje como obra independiente subestimaría la incertidumbre porque una misma cuadrilla comparte condiciones, hábitos y conectividad.

| Hipótesis | Comparación y métrica | Control de sesgo |
|---|---|---|
| El panel permite preparar el corte en menos tiempo | Comparar conciliación habitual y Katena desde la recepción del último parte hasta el borrador correcto. Registrar minutos, diferencia pareada, mediana y percentil 90. | Contrabalancear el orden con casos equivalentes y el mismo criterio de corrección. Incluir tiempo de revisión y rescate manual. |
| Los respaldos se consiguen antes del cierre | Medir al corte $N(S+U)-N(S)$, donde $U$ es el área terminada sin respaldo. Reportar CLP y proporción sobre $N(S+U)$ cuando sea positivo. | Comparar cortes similares por tamaño, avance y contrato. Registrar por separado retraso de presentación y días desde vencimiento hasta pago. Identificar pagos aún pendientes como observaciones censuradas. |
| La extracción conserva el sentido del parte | Dos revisores etiquetan obra, lote, porcentaje e incidencia y resuelven desacuerdos. Medir precisión $VP/(VP+FP)$, exhaustividad $VP/(VP+FN)$, tasa de revisión manual y falsos positivos ponderados por CLP. | Separar entrenamiento o ajuste de instrucciones y evaluación por obra. Estratificar voz, texto, fotos, ambigüedad y ruido. Informar los denominadores y marcar métricas indefinidas cuando sean cero. |
| La fecha proyectada aporta información | Reconstruir cada pronóstico solo con información disponible ese día. Comparar contra fecha contractual y capacidad declarada con error absoluto medio en días, sesgo firmado y proporción de obras con pronóstico. | Separar horizontes de predicción. No evaluar solo obras con reportes frecuentes. Informar cuántas siguen abiertas y cuántas tienen menos de tres días con avance. |
| La fachada ayuda a localizar excepciones | Comparar fachada y tabla con los mismos estados. Pedir ubicar el lote sin respaldo, explicar el neto y corregir un avance. Medir éxito sin ayuda, errores y tiempo por tarea. | Alternar diseños y casos, registrar tamaño de pantalla, experiencia previa y uso de teclado. Analizar errores de autorización por separado aunque el tiempo mejore. |

Para cuantificar incertidumbre, remuestrear obras completas en las comparaciones operativas y participantes completos en las tareas pareadas. Reportar intervalos bootstrap del 95 % y número de unidades independientes. Con pocas obras, mostrar además cada diferencia individual y evitar inferencias poblacionales. Definir antes del ensayo el ahorro mínimo útil y el máximo error financiero admisible. Una reducción de tiempo con más cobros improcedentes no sería suficiente para recomendar adopción.

## Operación y responsabilidad

| Pregunta de la rúbrica | Respuesta operativa |
|---|---|
| ¿Quién es el dueño? | El responsable de la pyme valida respaldos, revisa las condiciones y responde por el corte. Los maestros reportan sobre sus obras y pueden consultar avance. Las herramientas financieras de la obra se reservan al responsable. |
| ¿Cuándo actúa? | Al recibir un parte, una pregunta, una evidencia o una acción del panel. El vigía revisa también condiciones de plazo, corte y cierre. |
| ¿Hasta dónde llega sola? | Registra los datos aceptados, calcula, alerta y prepara la información para decidir. El dueño autoriza y realiza las gestiones externas. |
| ¿Cómo se corrige? | Revisar el original, corregir el porcentaje o retirar un respaldo cuando esté permitido. La bitácora registra la corrección. Para un cobro observado, registrar el motivo y revisar el detalle antes de reenviarlo. |
| ¿Qué necesita una empresa? | Un contrato representable por lotes, precio unitario y descuentos, teléfonos y roles, ficha de fechas, WhatsApp Business, credenciales de inferencia, HTTPS y persistencia. Acordar quién revisa cada evidencia y cómo se concilia con la constructora. |

### Primer corte en una empresa

La oficina técnica carga una obra y concilia superficies, lotes ya reconocidos, precio, anticipo y retención con el último estado aceptado. El responsable verifica teléfonos y permisos con un parte de prueba. Durante el primer corte, prepara en paralelo la planilla habitual y el borrador de Katena. Ante una diferencia, detiene la presentación y compara lote por lote, después los descuentos y finalmente el redondeo. Si falta un respaldo o el contrato exige una regla que el sistema no representa, conserva el procedimiento habitual y registra la causa.

### Despliegue y datos

Seguir la [guía del bot](bot-whatsapp/README.md#con-obras-reales) para importar el plan con `app.bitacora importar` y registrar sus fechas con `app.panel.ficha`. Sin ficha, la obra no aparece en el panel. En producción desactivar `MODO_DEMO`. El [Dockerfile](Dockerfile) y [Railway](railway.json) esperan un servicio con almacenamiento persistente en `/data`. Respaldar de forma consistente la base y los adjuntos y probar la restauración.

[El acceso](bot-whatsapp/app/panel/acceso.py) separa mediante firmas HMAC el enlace de 30 minutos de la sesión de siete días. La [cookie del panel](bot-whatsapp/app/panel/api.py) usa `HttpOnly`, `SameSite=Lax` y `Secure` bajo HTTPS. Los POST del panel requieren `X-Panel: 1`. La autorización se vuelve a comprobar en el servidor. Con `MODO_DEMO=1`, quien abre `/panel` sin sesión mira el panel de la demo y no puede cambiar nada. Se cierra con `PANEL_ABIERTO=0` y nunca ocurre fuera de la demo. Quien posea el enlace vigente puede usarlo, por lo que se deben evitar URL con tokens en registros compartidos.

Antes de operar con datos reales, definir retención de audios, fotos, RUT, teléfonos y conversaciones, revisar el envío a proveedores externos y acordar revocación de accesos. Para contratos con partidas a precios distintos, pagos parciales por lote o liberación posterior de retenciones, ampliar el modelo y verificarlo con estados de pago conciliados.

## Avance de la hackathon y trazabilidad

**Punto de partida verificable.** El [README del 17 de diciembre](https://github.com/hack-cchc-2026/bedrock-enterprises/blob/0195b9f/README.md) identifica al equipo y al evento en tres líneas. La declaración de trabajo previo entregada a la organización no consta en esta copia. Para acreditar el avance frente a lo declarado, corresponde contrastar ese documento con los hitos siguientes. Git permite fechar incorporaciones al repositorio, pero por sí solo no acredita cuándo se concibió o escribió cada parte.

| Jornada | Cambio visible en el historial | Cómo comprobar su aporte |
|---|---|---|
| 18 de diciembre | Sin commits fechados ese día en el historial revisado. | Se toma el README inicial como referencia. No se atribuyen funcionalidades a esta jornada sin evidencia adicional. |
| 19 de diciembre | Entran el bot, procesamiento de audio, bitácora, contrato y panel. El primer código de producto figura a las 15:53, hora de Chile. | [Prueba del corte](bot-whatsapp/tests/test_terreno.py) y [pruebas de contrato](bot-whatsapp/tests/test_contrato.py). El parte cambia el avance y la revisión cambia el neto. |
| 20 de diciembre | Se integran la vista en vivo, correcciones con impacto económico y aclaraciones numeradas en `main`. | [Proceso](bot-whatsapp/tests/test_proceso.py) y [avisos](bot-whatsapp/tests/test_avisos.py). Ante «nos cerraron una parte del piso 3», responder «2» permite distinguir todo el piso de un solo lote. |

Desde la raíz, estos comandos permiten auditar el cambio sin incluir herramientas de desarrollo, dependencias ni archivos compilados en la comparación del producto.

```bash
git show 0195b9f:README.md
git log --reverse --format='%h %ai %s' 0195b9f..f0499e9 -- bot-whatsapp/app bot-whatsapp/tests bot-whatsapp/panel_web/src
git diff --stat 0195b9f f0499e9 -- bot-whatsapp/app bot-whatsapp/tests bot-whatsapp/panel_web/src
```

| Evidencia en Git | Qué se puede inspeccionar |
|---|---|
| [0195b9f](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/0195b9f), 17 de diciembre | El README inicial identifica al equipo. Conviene cotejarlo con la declaración de trabajo previo entregada en el registro. |
| [f7f0b04](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/f7f0b04), [657d0e2](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/657d0e2) y [a0e1a6e](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/a0e1a6e), 19 de diciembre | Bot de boletas, audio y conexión de los reportes con la bitácora y el borrador. |
| [81ee358](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/81ee358) y [2044bf2](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/2044bf2), 19 de diciembre | API del panel, consultas, vigía, rediseño y simulación de la jornada. |
| [f07c3d9](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/f07c3d9), [8faad2d](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/8faad2d), [ae76f6a](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/ae76f6a) y [d1ff5fe](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/d1ff5fe), 19 de diciembre | Versiones del contrato, ritmo, cuadrilla y notificaciones web. |
| [7b17e61](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/7b17e61) y [f09c3de](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/f09c3de) | Simulación diaria de imprevistos, costes, utilidad e integración con el panel. |
| [5af020d](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/5af020d), [e311cb5](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/e311cb5), [55353f6](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/55353f6), [d627b05](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/d627b05) y [b521646](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/b521646), 19 y 20 de diciembre | Optimización entre obras, avisos cortos con página de detalle, segunda lectura antes de anotar, respaldo comprobable y evaluación del agente. |
| [789f66b](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/789f66b) y [f0499e9](https://github.com/hack-cchc-2026/bedrock-enterprises/commit/f0499e9), 20 de diciembre | Correcciones en vivo y preguntas con opciones numeradas, incluidas pruebas de respuestas y filtros. |

**Autoría y dependencias.** El equipo desarrolló las reglas de obra, liquidación, bitácora, integración de canales, consultas, vigía y visualización por palmetas. Claude Code y Codex asistieron en desarrollo y documentación. Se integran Claude, Whisper, FastAPI, Pydantic, SQLite, React, React Router, Vite, Tailwind CSS, TanStack Query, Radix UI, Sonner, DM Sans (licencia OFL) y Web Push. El aspecto del panel se revisó con la skill [unslop](https://github.com/heydamir/unslop) de Damir Sokolovsky (@heydamir), CC BY 4.0. El repositorio incluye recursos de ECC en [third_party](third_party/).

Al actualizar la rama, revisar el commit de referencia, repetir los ensayos, verificar que el cliente compilado coincida con las fuentes y contrastar los hitos con la declaración del equipo. Mantener separados resultados de simulación, mediciones en obras reales y cambios propuestos.
