"""Cliente mínimo de la WhatsApp Cloud API: descargar archivos y mandar mensajes."""
import hashlib
import hmac
import logging

import httpx

from . import config, panel

log = logging.getLogger(__name__)


def _headers() -> dict:
    return {"Authorization": f"Bearer {config.WHATSAPP_TOKEN}"}


def firma_valida(cuerpo: bytes, firma_header: str | None) -> bool:
    """Comprueba que el webhook viene de Meta (header X-Hub-Signature-256).

    Meta firma el cuerpo con el App Secret usando HMAC-SHA256. Si no configuraste
    WHATSAPP_APP_SECRET, se omite la verificación (solo recomendable en pruebas).
    """
    if not config.WHATSAPP_APP_SECRET:
        return True
    if not firma_header or not firma_header.startswith("sha256="):
        return False
    esperado = hmac.new(config.WHATSAPP_APP_SECRET.encode(), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, firma_header.removeprefix("sha256="))


async def descargar_media(media_id: str) -> tuple[bytes, str]:
    """Dos pasos: (1) pedir la URL del archivo con su ID, (2) bajarlo con el token.
    La URL dura solo 5 minutos, por eso se baja de inmediato."""
    if media_id.startswith("sim-"):
        return panel.media_local(media_id)
    async with httpx.AsyncClient(timeout=60) as cliente:
        r = await cliente.get(
            f"{config.GRAPH_URL}/{media_id}",
            params={"phone_number_id": config.WHATSAPP_PHONE_NUMBER_ID},
            headers=_headers(),
        )
        r.raise_for_status()
        info = r.json()
        r2 = await cliente.get(info["url"], headers=_headers())
        r2.raise_for_status()
        return r2.content, info.get("mime_type", r2.headers.get("content-type", "image/jpeg"))


async def enviar_texto(telefono: str, texto: str, responder_a: str | None = None) -> bool:
    """False si Meta lo rechazó. Por ejemplo, el número de prueba solo le escribe a los teléfonos de su lista."""
    if panel.registrar_salida(telefono, texto):
        return True
    return await _enviar(telefono, {"type": "text", "text": {"body": texto[:4096], "preview_url": False}}, responder_a) is not None


async def enviar_opciones(telefono: str, texto: str, botones=(), lista=(), boton="Elegir") -> str | None:
    """Texto con hasta 3 botones (id, título) o una lista (id, título, detalle). Devuelve el id del mensaje.

    Si Meta no acepta las opciones, manda el texto solo: un aviso nunca se pierde por un botón.
    """
    nombres = " ".join(f"[{x[1]}]" for x in (*botones, *lista))
    if panel.registrar_salida(telefono, f"{texto}\n\n{nombres}" if nombres else texto):
        return ""
    solo = {"type": "text", "text": {"body": texto[:4096], "preview_url": False}}
    if not (botones or lista):
        return await _enviar(telefono, solo)
    if len(texto) > 1024:  # tope de Meta para mensajes con opciones: los botones van aparte
        enviado = await _enviar(telefono, solo)
        texto = "¿Qué quieres hacer?"
    else:
        enviado = None
    accion = {"buttons": [{"type": "reply", "reply": {"id": i, "title": t[:20]}} for i, t in botones[:3]]} if botones else {
        "button": boton[:20], "sections": [{"title": "Tus obras", "rows": [
            {"id": i, "title": t[:24], "description": d[:72]} for i, t, d in lista[:10]]}]}
    con_opciones = {"type": "interactive", "interactive": {
        "type": "button" if botones else "list", "body": {"text": texto}, "action": accion}}
    opciones = await _enviar(telefono, con_opciones)
    if enviado is not None:
        return enviado
    return opciones if opciones is not None else await _enviar(telefono, solo)


async def _enviar(telefono: str, contenido: dict, responder_a: str | None = None) -> str | None:
    """El id que le puso Meta, o None si lo rechazó."""
    if not config.WHATSAPP_TOKEN:
        log.warning("Falta WHATSAPP_TOKEN: el mensaje queda solo en el panel")
        return None
    cuerpo = {"messaging_product": "whatsapp", "to": telefono, **contenido}
    if responder_a:
        cuerpo["context"] = {"message_id": responder_a}  # aparece como "respuesta" al mensaje
    async with httpx.AsyncClient(timeout=30) as cliente:
        r = await cliente.post(
            f"{config.GRAPH_URL}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages",
            json=cuerpo,
            headers=_headers(),
        )
    if r.status_code >= 400:
        log.error("Error enviando mensaje a %s: %s", telefono, r.text)
        return None
    try:
        return r.json()["messages"][0]["id"]
    except (ValueError, KeyError, IndexError, TypeError):
        return ""


async def marcar_leido(message_id: str) -> None:
    """Pone los dos ticks azules para que el trabajador sepa que llegó."""
    if message_id.startswith("sim-") or not config.WHATSAPP_TOKEN:
        return
    async with httpx.AsyncClient(timeout=15) as cliente:
        await cliente.post(
            f"{config.GRAPH_URL}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages",
            json={"messaging_product": "whatsapp", "status": "read", "message_id": message_id},
            headers=_headers(),
        )
