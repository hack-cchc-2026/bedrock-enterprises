"""Le pasa la foto (o PDF) a Claude y obtiene los datos de la boleta como JSON.

Truco: en vez de pedirle "respóndeme en JSON" y rezar, se define una *herramienta*
(tool) con un esquema JSON y se obliga a Claude a usarla (tool_choice). Así la
respuesta siempre viene con la estructura correcta.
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
    "description": "Registra los datos leídos de una boleta o factura chilena.",
    "input_schema": {
        "type": "object",
        "properties": {
            "es_documento_valido": {
                "type": "boolean",
                "description": "true si la imagen es una boleta, factura o comprobante de compra/pago",
            },
            "legible": {"type": "boolean", "description": "false si está borrosa, cortada o no se leen los montos"},
            "tipo_documento": {
                "type": "string",
                "enum": ["boleta_electronica", "boleta_papel", "factura", "nota_de_venta",
                         "voucher_tarjeta", "ticket", "otro"],
                "description": "nota_de_venta = comprobante no tributario (sin timbre SII)",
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
                        "precio_total": {"type": ["integer", "null"]},
                    },
                    "required": ["descripcion"],
                },
            },
            "observaciones": {
                "type": ["string", "null"],
                "description": "Algo raro: total no cuadra, falta el RUT, parece duplicada, etc.",
            },
        },
        "required": ["es_documento_valido", "legible", "tipo_documento", "monto_total", "categoria"],
    },
}

INSTRUCCIONES = """Eres un asistente que lee boletas y facturas chilenas enviadas por trabajadores
para rendir gastos. Lee la imagen y SIEMPRE responde llamando a la herramienta
registrar_boleta (una sola vez), sin escribir texto aparte. Aunque la imagen no sea
una boleta o no se lea, llama igual a la herramienta con es_documento_valido o
legible en false.

Reglas:
- Los montos son pesos chilenos: "$12.990" significa 12990 (el punto separa miles, no decimales).
- En boletas el IVA viene incluido en el total; si aparece "IVA incluido" o "El IVA de esta boleta es", úsalo.
- Si un dato no aparece o no se lee con seguridad, pon null. No inventes RUT ni folios.
- La fecha va en AAAA-MM-DD. Las boletas chilenas usan DD-MM-AAAA o DD/MM/AAAA.
- Si la imagen no es un comprobante de compra (una selfie, un meme, otra cosa), es_documento_valido=false.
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
    contenido_msg = [bloque_archivo(contenido, mime)]
    if texto_extra:
        contenido_msg.append({"type": "text", "text": f"Comentario del trabajador: {texto_extra}"})
    else:
        contenido_msg.append({"type": "text", "text": "Lee esta boleta."})

    # Algunos modelos no aceptan tool_choice forzado ("tool"/"any"), así que se usa
    # "auto" y las instrucciones le exigen llamar a la herramienta. Si aun así
    # contesta con texto, se intenta leer un JSON desde ese texto.
    mensajes = [{"role": "user", "content": contenido_msg}]
    for intento in range(2):
        respuesta = await _cliente_claude().messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=4096,
            system=INSTRUCCIONES,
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
