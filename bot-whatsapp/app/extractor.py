"""Le pasa a Claude la foto/PDF de una boleta, o la transcripción de un audio
donde el trabajador dicta la compra, y obtiene los datos como JSON.

Truco: en vez de pedirle "respóndeme en JSON" y rezar, se define una *herramienta*
(tool) con un esquema JSON y las instrucciones le exigen usarla. Así la respuesta
viene con la estructura correcta. Si igual contesta con texto, hay respaldos.
"""
import base64
import json

from anthropic import AsyncAnthropic

from . import config

CATEGORIAS = [
    "alimentacion", "combustible", "transporte", "peajes_estacionamiento",
    "materiales_herramientas", "alojamiento", "insumos_oficina", "otro",
]

HERRAMIENTA = {
    "name": "registrar_boleta",
    "description": "Registra los datos de una compra: leída de una boleta/factura chilena o dictada por audio.",
    "input_schema": {
        "type": "object",
        "properties": {
            "es_documento_valido": {
                "type": "boolean",
                "description": "true si es un comprobante de compra/pago, o si el audio describe una compra",
            },
            "legible": {
                "type": "boolean",
                "description": "false si está borrosa/cortada, o si en el audio no se entienden los montos",
            },
            "tipo_documento": {
                "type": "string",
                "enum": ["boleta_electronica", "boleta_papel", "factura", "nota_de_venta",
                         "voucher_tarjeta", "ticket", "declaracion_audio", "otro"],
                "description": "nota_de_venta = comprobante no tributario (sin timbre SII); "
                               "declaracion_audio = compra dictada por audio, sin documento",
            },
            "rut_emisor": {"type": ["string", "null"], "description": "RUT del comercio, formato 12.345.678-9"},
            "razon_social": {"type": ["string", "null"], "description": "Nombre del comercio"},
            "folio": {"type": ["string", "null"], "description": "Número de boleta/factura (N° o Folio)"},
            "fecha_emision": {"type": ["string", "null"], "description": "Fecha en formato AAAA-MM-DD"},
            "monto_neto": {"type": ["integer", "null"], "description": "Monto neto en pesos, sin puntos"},
            "iva": {"type": ["integer", "null"], "description": "IVA en pesos, sin puntos"},
            "monto_total": {"type": ["integer", "null"], "description": "Total pagado en pesos chilenos, sin puntos"},
            "medio_pago": {"type": ["string", "null"], "enum": ["efectivo", "debito", "credito", "transferencia", "otro", None]},
            "categoria": {"type": "string", "enum": CATEGORIAS},
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "descripcion": {"type": "string"},
                        "cantidad": {"type": ["number", "null"]},
                        "unidad": {"type": ["string", "null"], "description": "unidad, m2, m, kg, caja, etc."},
                        "precio_unitario": {"type": ["integer", "null"]},
                        "precio_total": {"type": ["integer", "null"]},
                    },
                    "required": ["descripcion"],
                },
            },
            "observaciones": {
                "type": ["string", "null"],
                "description": "Nota INTERNA para el encargado de rendiciones (el trabajador no la ve). "
                               "Máximo 1-2 frases, sin cálculos paso a paso. Solo lo relevante para revisar: "
                               "supuestos hechos, datos dudosos, documento no tributario. null si no hay nada.",
            },
            "aviso_trabajador": {
                "type": ["string", "null"],
                "description": "Pregunta corta para el TRABAJADOR, solo si el total o la cantidad quedaron en duda "
                               "y él debe confirmarlo (ej: '¿Eran 3 m² o 3 cajas?'). Una frase, tono amable y "
                               "directo, sin explicar tu razonamiento ni repetir los datos. null en cualquier otro caso.",
            },
        },
        "required": ["es_documento_valido", "legible", "tipo_documento", "monto_total", "categoria"],
    },
}

INSTRUCCIONES = """Eres un asistente que registra compras de trabajadores chilenos para rendir gastos.
SIEMPRE responde llamando a la herramienta registrar_boleta (una sola vez), sin escribir
texto aparte. Aunque no sea una compra o no se entienda, llama igual a la herramienta con
es_documento_valido o legible en false.

Reglas:
- Los montos son pesos chilenos: "$12.990" significa 12990 (el punto separa miles, no decimales).
- En boletas el IVA viene incluido en el total; si aparece "IVA incluido" o "El IVA de esta boleta es", úsalo.
- Si un dato no aparece o no se lee con seguridad, pon null. No inventes RUT ni folios.
- La fecha va en AAAA-MM-DD. Las boletas chilenas usan DD-MM-AAAA o DD/MM/AAAA.
- Si la imagen no es un comprobante de compra (una selfie, un meme, otra cosa), es_documento_valido=false.
- La descripción de cada ítem va corta y limpia, como en una boleta (ej: "Pintura látex blanca galón").
- observaciones es para el encargado y aviso_trabajador para el trabajador: no los mezcles.
  aviso_trabajador casi siempre es null; úsalo solo si el monto registrado podría estar mal.
"""

INSTRUCCIONES_AUDIO = """
El trabajador NO mandó una boleta: contó la compra en un mensaje o un audio, y aquí va el texto
o la transcripción automática (puede traer errores de transcripción). Para este caso:
- tipo_documento = "declaracion_audio". RUT, folio, neto e IVA van en null salvo que los diga.
- es_documento_valido = true si describe una compra; false si habla de otra cosa.
- legible = false si no se entiende qué compró o cuánto pagó.
- Arma un ítem por producto con cantidad, unidad y precio_unitario si los dice.
- Si no dice el total, calcúlalo como suma de cantidad × precio_unitario (no expliques el cálculo).
- Números dichos en palabras: "tres lucas" = 3000, "una luca" = 1000, "quinientas" = 500.
- Si se corrige ("a 12 mil, no, perdón, a 14.500") usa el valor corregido, sin comentarlo.
- La transcripción puede tener errores ("ferrodería" = ferretería): corrígelos en silencio.
- Si hay ambigüedad que cambia el monto (por ejemplo "3 pisos a 3.000 el metro cuadrado" sin
  decir cuántos m2), calcula con el supuesto más directo y pon en aviso_trabajador una pregunta
  corta para que lo confirme.
"""

TIPOS_IMAGEN = {"image/jpeg", "image/png", "image/webp", "image/gif"}

_cliente: AsyncAnthropic | None = None


def _cliente_claude() -> AsyncAnthropic:
    global _cliente
    if _cliente is None:
        _cliente = AsyncAnthropic(api_key=config.ANTHROPIC_API_KEY)
    return _cliente


def bloque_archivo(contenido: bytes, mime: str) -> dict:
    mime = mime.split(";")[0].strip().lower()
    datos = base64.standard_b64encode(contenido).decode()
    if mime in TIPOS_IMAGEN:
        return {"type": "image", "source": {"type": "base64", "media_type": mime, "data": datos}}
    if mime == "application/pdf":
        return {"type": "document", "source": {"type": "base64", "media_type": mime, "data": datos}}
    raise ValueError(f"Tipo de archivo no soportado: {mime}")


async def analizar_boleta(contenido: bytes, mime: str, texto_extra: str | None = None) -> dict:
    """Foto o PDF de una boleta."""
    contenido_msg = [bloque_archivo(contenido, mime)]
    if texto_extra:
        contenido_msg.append({"type": "text", "text": f"Comentario del trabajador: {texto_extra}"})
    else:
        contenido_msg.append({"type": "text", "text": "Lee esta boleta."})
    return await _llamar_claude(contenido_msg, INSTRUCCIONES)


async def analizar_texto(transcripcion: str) -> dict:
    """Compra dictada por audio (ya transcrita a texto)."""
    contenido_msg = [{"type": "text", "text": f"Mensaje del trabajador:\n«{transcripcion}»"}]
    return await _llamar_claude(contenido_msg, INSTRUCCIONES + INSTRUCCIONES_AUDIO)


async def _llamar_claude(contenido_msg: list, sistema: str) -> dict:
    # Algunos modelos no aceptan tool_choice forzado ("tool"/"any"), así que se usa
    # "auto" y las instrucciones le exigen llamar a la herramienta. Si aun así
    # contesta con texto, se intenta leer un JSON desde ese texto.
    mensajes = [{"role": "user", "content": contenido_msg}]
    for _intento in range(2):
        respuesta = await _cliente_claude().messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=4096,
            system=sistema,
            tools=[HERRAMIENTA],
            tool_choice={"type": "auto"},
            messages=mensajes,
        )
        for bloque in respuesta.content:
            if bloque.type == "tool_use" and bloque.name == "registrar_boleta":
                return dict(bloque.input)
        datos = _json_desde_texto(respuesta)
        if datos is not None:
            return datos
        # Segundo intento: se le recuerda que debe usar la herramienta
        mensajes = mensajes + [
            {"role": "assistant", "content": respuesta.content},
            {"role": "user", "content": "Llama ahora a la herramienta registrar_boleta con los datos."},
        ]
    raise RuntimeError("Claude no devolvió los datos de la boleta")


def _json_desde_texto(respuesta) -> dict | None:
    texto = "".join(b.text for b in respuesta.content if b.type == "text")
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fin <= inicio:
        return None
    try:
        datos = json.loads(texto[inicio : fin + 1])
    except json.JSONDecodeError:
        return None
    return datos if isinstance(datos, dict) and "monto_total" in datos else None
