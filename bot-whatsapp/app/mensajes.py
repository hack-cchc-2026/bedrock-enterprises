"""Textos que el bot le manda al trabajador.

Estilo: corto, claro y sin emojis. El trabajador solo ve lo que necesita
(qué quedó registrado y, si hace falta, una pregunta). Las notas internas
(observaciones, transcripción) quedan en la base de datos para el encargado.
"""

AYUDA = (
    "Hola, soy Catena, el asistente para rendir boletas.\n\n"
    "*Para rendir una compra:*\n"
    "- Mándame una foto de la boleta o factura (también sirve el PDF).\n"
    "- Si no tienes la boleta, mándame un audio contando qué compraste, dónde y cuánto pagaste.\n\n"
    "*Comandos:*\n"
    "- *resumen*: lo que llevas rendido este mes\n"
    "- *anular*: borra la última compra que registraste\n"
    "- *ayuda*: este mensaje"
)

NO_PERMITIDO = "Este número no está habilitado para rendir boletas. Habla con tu encargado."
PROCESANDO = "Recibí tu boleta. La estoy revisando."
PROCESANDO_FOTO = "Recibí tu foto. La estoy revisando."
PROCESANDO_AUDIO = "Recibí tu audio. Lo estoy revisando."
ERROR = "No pude procesar el archivo. Intenta mandarlo de nuevo en unos minutos."
TIPO_NO_SOPORTADO = "Solo puedo recibir fotos, PDF o audios. Mándame una foto de la boleta o cuéntame la compra en un audio."
AUDIO_VACIO = "No logré escuchar el audio. Mándalo de nuevo hablando cerca del teléfono."
AUDIO_NO_DISPONIBLE = "Por ahora no puedo recibir audios. Mándame una foto de la boleta."

CATEGORIAS_LEGIBLES = {
    "alimentacion": "Alimentación",
    "combustible": "Combustible",
    "transporte": "Transporte",
    "peajes_estacionamiento": "Peajes y estacionamiento",
    "materiales_herramientas": "Materiales y herramientas",
    "alojamiento": "Alojamiento",
    "insumos_oficina": "Insumos de oficina",
    "otro": "Otro",
}


def pesos(n) -> str:
    if n is None:
        return "sin monto"
    return "$" + f"{int(n):,}".replace(",", ".")


def categoria(c) -> str:
    return CATEGORIAS_LEGIBLES.get(c or "otro", (c or "otro").replace("_", " ").capitalize())


def _cantidad(n) -> str:
    return f"{int(n)}" if float(n).is_integer() else f"{n}".replace(".", ",")


def _linea_item(it: dict) -> str:
    desc = it.get("descripcion") or "Ítem"
    if it.get("cantidad") is not None and it.get("precio_unitario") is not None:
        return f"- {desc}: {_cantidad(it['cantidad'])} x {pesos(it['precio_unitario'])} = {pesos(it.get('precio_total'))}"
    if it.get("precio_total") is not None:
        return f"- {desc}: {pesos(it['precio_total'])}"
    return f"- {desc}"


def confirmacion(datos: dict, id_boleta: int) -> str:
    es_audio = datos.get("tipo_documento") == "declaracion_audio" or bool(datos.get("transcripcion"))
    pregunta = (datos.get("aviso_trabajador") or "").strip()

    if not datos.get("es_documento_valido"):
        if es_audio:
            return "No entendí una compra en el audio. Cuéntame qué compraste, dónde y cuánto pagaste."
        return "Eso no parece una boleta o factura. Mándame una foto de la boleta completa."
    if not datos.get("legible"):
        if es_audio:
            return pregunta or "Me faltan datos para registrar la compra. Dime qué compraste y cuánto pagaste."
        return (
            "No alcanzo a leer bien la boleta. Sácale otra foto con buena luz, "
            "con la boleta estirada y completa."
        )

    titulo = "Compra registrada" if es_audio else "Boleta registrada"
    lineas = [f"*{titulo}* (N° {id_boleta})", ""]
    lineas.append(f"Comercio: {datos.get('razon_social') or 'sin identificar'}")
    if datos.get("rut_emisor"):
        lineas.append(f"RUT: {datos['rut_emisor']}")
    if datos.get("folio"):
        lineas.append(f"Folio: {datos['folio']}")
    if datos.get("fecha_emision"):
        lineas.append(f"Fecha: {datos['fecha_emision']}")
    lineas.append(f"Categoría: {categoria(datos.get('categoria'))}")

    items = datos.get("items") or []
    if items:
        lineas.append("")
        for it in items[:8]:
            lineas.append(_linea_item(it))
        if len(items) > 8:
            lineas.append(f"- y {len(items) - 8} ítems más")

    lineas += ["", f"*Total: {pesos(datos.get('monto_total'))}*"]

    if pregunta:
        lineas += ["", pregunta]
    if es_audio:
        lineas += ["", "Si consigues la boleta, mándame la foto para dejar el respaldo."]
    lineas += ["", "Si algo está mal, escribe *anular* y vuelve a mandarla."]
    return "\n".join(lineas)


def resumen(r: dict) -> str:
    if r["cantidad"] == 0:
        return f"No tienes compras registradas en {r['anio_mes']}."
    lineas = [f"*Resumen {r['anio_mes']}*", f"{r['cantidad']} compras, total *{pesos(r['total'])}*", ""]
    for c in r["por_categoria"]:
        lineas.append(f"- {categoria(c['categoria'])}: {pesos(c['total'])} ({c['n']})")
    return "\n".join(lineas)


def anulada(fila: dict | None) -> str:
    if fila is None:
        return "No tienes compras para anular."
    return (
        f"Anulé la compra N° {fila['id']} "
        f"({fila.get('razon_social') or 'sin comercio'}, {pesos(fila.get('monto_total'))})."
    )
