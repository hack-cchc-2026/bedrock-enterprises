"""Textos que el bot le manda al trabajador."""

AYUDA = (
    "👋 Hola, soy el bot de rendición de boletas.\n\n"
    "📸 *Mándame una foto de tu boleta* (o el PDF) y yo saco los datos.\n"
    "Si quieres, escribe un comentario en la misma foto (ej: \"almuerzo obra Quilicura\").\n\n"
    "Comandos:\n"
    "• *resumen* → lo que llevas rendido este mes\n"
    "• *anular* → borra la última boleta que mandaste\n"
    "• *ayuda* → este mensaje"
)

NO_PERMITIDO = "Este número no está habilitado para rendir boletas. Habla con tu encargado/a."
PROCESANDO = "⏳ Recibí tu boleta, la estoy revisando…"
ERROR = "😕 Tuve un problema leyendo el archivo. Intenta mandarla de nuevo en un rato."
TIPO_NO_SOPORTADO = "Solo puedo leer fotos (JPG/PNG) o PDF. Mándame la boleta como foto, porfa."


def pesos(n) -> str:
    if n is None:
        return "—"
    return "$" + f"{int(n):,}".replace(",", ".")


def confirmacion(datos: dict, id_boleta: int) -> str:
    if not datos.get("es_documento_valido"):
        return "🤔 Eso no parece una boleta ni factura. Mándame una foto de la boleta completa."
    if not datos.get("legible"):
        return (
            "📷 La foto salió borrosa o cortada y no alcanzo a leer bien los montos.\n"
            "Tips: buena luz, boleta estirada sobre una mesa, que salga entera."
        )

    lineas = [
        f"✅ *Boleta registrada* (N° interno {id_boleta})",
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
            lineas.append(f"  • {it.get('descripcion')} {pesos(it.get('precio_total'))}")
        if len(items) > 6:
            lineas.append(f"  … y {len(items) - 6} ítems más")

    if datos.get("observaciones"):
        lineas += ["", f"⚠️ {datos['observaciones']}"]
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
