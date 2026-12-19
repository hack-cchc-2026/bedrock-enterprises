"""Textos que el bot le manda al trabajador."""

AYUDA = (
    "👋 Hola, soy el bot de rendición de boletas.\n\n"
    "📸 *Mándame una foto de tu boleta* (o el PDF) y yo saco los datos.\n"
    "Si quieres, escribe un comentario en la misma foto (ej: \"almuerzo obra Quilicura\").\n\n"
    "🎙️ *¿No tienes la boleta a mano?* Mándame un audio contando la compra, por ejemplo:\n"
    "\"Compré 3 cajas de tornillos a 4.500 cada una en el Sodimac de Huechuraba, pagué con débito\".\n\n"
    "Comandos:\n"
    "• *resumen* → lo que llevas rendido este mes\n"
    "• *anular* → borra la última boleta que mandaste\n"
    "• *ayuda* → este mensaje"
)

NO_PERMITIDO = "Este número no está habilitado para rendir boletas. Habla con tu encargado/a."
PROCESANDO = "⏳ Recibí tu boleta, la estoy revisando…"
PROCESANDO_FOTO = "⏳ Recibí tu foto, la estoy revisando…"
PROCESANDO_AUDIO = "🎧 Recibí tu audio, lo estoy escuchando…"
ERROR = "😕 Tuve un problema leyendo el archivo. Intenta mandarla de nuevo en un rato."
TIPO_NO_SOPORTADO = "Puedo leer fotos (JPG/PNG), PDF o audios. Mándame la boleta como foto o cuéntamela en un audio."
AUDIO_VACIO = "🔇 No alcancé a entender nada en el audio. ¿Me lo mandas de nuevo, hablando un poco más cerca del teléfono?"
AUDIO_NO_DISPONIBLE = "🎙️ Por ahora no puedo escuchar audios. Mándame una foto de la boleta, porfa."


def pesos(n) -> str:
    if n is None:
        return "—"
    return "$" + f"{int(n):,}".replace(",", ".")


def _cantidad(n) -> str:
    if n is None:
        return ""
    return f"{int(n)}" if float(n).is_integer() else f"{n}".replace(".", ",")


def _linea_item(it: dict) -> str:
    partes = [f"  • {it.get('descripcion')}"]
    if it.get("cantidad") is not None and it.get("precio_unitario") is not None:
        unidad = f" {it['unidad']}" if it.get("unidad") else ""
        partes.append(f"({_cantidad(it['cantidad'])}{unidad} × {pesos(it['precio_unitario'])})")
    partes.append(pesos(it.get("precio_total")))
    return " ".join(partes)


def confirmacion(datos: dict, id_boleta: int) -> str:
    es_audio = datos.get("tipo_documento") == "declaracion_audio" or bool(datos.get("transcripcion"))
    escuche = f"🗣️ Entendí: «{datos['transcripcion']}»\n\n" if datos.get("transcripcion") else ""

    if not datos.get("es_documento_valido"):
        if es_audio:
            return escuche + "🤔 No logré entender una compra en el audio. Cuéntame qué compraste, dónde y cuánto pagaste."
        return "🤔 Eso no parece una boleta ni factura. Mándame una foto de la boleta completa."
    if not datos.get("legible"):
        if es_audio:
            nota = f"\n⚠️ {datos['observaciones']}" if datos.get("observaciones") else ""
            return escuche + "🤔 Me faltan datos para registrar la compra (qué compraste o cuánto pagaste)." + nota
        return (
            "📷 La foto salió borrosa o cortada y no alcanzo a leer bien los montos.\n"
            "Tips: buena luz, boleta estirada sobre una mesa, que salga entera."
        )

    titulo = "Compra registrada por audio" if es_audio else "Boleta registrada"
    lineas = [
        escuche + f"✅ *{titulo}* (N° interno {id_boleta})",
        "",
        f"🏪 {datos.get('razon_social') or 'Comercio no identificado'}",
    ]
    if datos.get("rut_emisor"):
        lineas.append(f"🆔 RUT {datos['rut_emisor']}")
    if datos.get("folio"):
        lineas.append(f"🧾 Folio {datos['folio']}")
    if datos.get("fecha_emision"):
        lineas.append(f"📅 {datos['fecha_emision']}")
    lineas.append(f"💰 *Total: {pesos(datos.get('monto_total'))}*")
    lineas.append(f"🏷️ Categoría: {datos.get('categoria', 'otro').replace('_', ' ')}")

    items = datos.get("items") or []
    if items:
        lineas.append("")
        for it in items[:6]:
            lineas.append(_linea_item(it))
        if len(items) > 6:
            lineas.append(f"  … y {len(items) - 6} ítems más")

    if datos.get("observaciones"):
        lineas += ["", f"⚠️ {datos['observaciones']}"]
    if es_audio:
        lineas += ["", "📎 Si después consigues la boleta, mándame la foto para dejar el respaldo."]
    lineas += ["", "Si algo está malo, escribe *anular* y vuelve a mandarla."]
    return "\n".join(lineas)


def resumen(r: dict) -> str:
    if r["cantidad"] == 0:
        return f"No tienes boletas registradas en {r['anio_mes']}."
    lineas = [f"📊 *Resumen {r['anio_mes']}*", f"{r['cantidad']} boletas · *{pesos(r['total'])}*", ""]
    for c in r["por_categoria"]:
        nombre = (c["categoria"] or "otro").replace("_", " ")
        lineas.append(f"• {nombre}: {pesos(c['total'])} ({c['n']})")
    return "\n".join(lineas)


def anulada(fila: dict | None) -> str:
    if fila is None:
        return "No tienes boletas para anular."
    return (
        f"🗑️ Anulé la boleta N° {fila['id']} "
        f"({fila.get('razon_social') or 'sin comercio'}, {pesos(fila.get('monto_total'))})."
    )
