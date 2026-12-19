"""Lista de qué está conectado y qué falta, para revisar el servidor sin consola. Nunca muestra claves."""
import os
from datetime import datetime

import httpx

from . import config, db, extractor
from .panel import base


def _falta(valor: str) -> bool:
    return not valor or valor.startswith(("PEGA_", "inventa-"))


async def _meta(cliente: httpx.AsyncClient) -> tuple[bool, str]:
    if _falta(config.WHATSAPP_TOKEN):
        return False, "Falta WHATSAPP_TOKEN"
    clave = {"Authorization": f"Bearer {config.WHATSAPP_TOKEN}"}
    r = await cliente.get(f"{config.GRAPH_URL}/{config.WHATSAPP_PHONE_NUMBER_ID}",
                          params={"fields": "display_phone_number"}, headers=clave)
    if r.status_code != 200:
        codigo = (r.json().get("error") or {}).get("code")
        return False, ("El token de Meta venció o está mal pegado" if codigo == 190
                       else f"Meta respondió con el error {codigo}. Revisa el token y WHATSAPP_PHONE_NUMBER_ID")
    texto = f"Número {r.json().get('display_phone_number')}"
    r = await cliente.get(f"{config.GRAPH_URL}/debug_token", params={"input_token": config.WHATSAPP_TOKEN}, headers=clave)
    vence = (r.json().get("data") or {}).get("expires_at") if r.status_code == 200 else None
    if vence == 0:
        texto += ". El token no vence"
    elif vence:
        texto += f". OJO: el token vence el {datetime.fromtimestamp(vence, base.TZ):%d-%m a las %H:%M}"
    return True, texto


async def _claude(_cliente) -> tuple[bool, str]:
    if _falta(config.ANTHROPIC_API_KEY):
        return False, "Falta ANTHROPIC_API_KEY"
    try:
        await extractor._cliente_claude().messages.create(
            model=config.CLAUDE_MODEL, max_tokens=5, timeout=20, messages=[{"role": "user", "content": "Responde: ok"}])
    except Exception as e:
        return False, f"La clave no funciona o no tiene saldo ({type(e).__name__})"
    return True, f"Responde con {config.CLAUDE_MODEL}"


async def _audios(cliente: httpx.AsyncClient) -> tuple[bool, str]:
    if config.TRANSCRIPCION != "api":
        return config.TRANSCRIPCION == "local", f"TRANSCRIPCION={config.TRANSCRIPCION}"
    if _falta(config.TRANSCRIPCION_API_KEY):
        return False, "Falta TRANSCRIPCION_API_KEY (la clave de Groq)"
    r = await cliente.get(f"{config.TRANSCRIPCION_API_URL.rstrip('/')}/models",
                          headers={"Authorization": f"Bearer {config.TRANSCRIPCION_API_KEY}"})
    return r.status_code == 200, (f"Transcribe con {config.TRANSCRIPCION_MODELO}" if r.status_code == 200
                                  else f"La clave no funciona (error {r.status_code})")


async def _mensajes(_cliente) -> tuple[bool, str]:
    if _falta(config.WHATSAPP_VERIFY_TOKEN) or _falta(config.WHATSAPP_APP_SECRET):
        return False, "Falta WHATSAPP_VERIFY_TOKEN o WHATSAPP_APP_SECRET"
    with db.conexion() as con:
        ultimo = con.execute("""SELECT max(creado_en) FROM conversaciones
                                WHERE direccion='entrada' AND tipo!='panel' AND telefono NOT LIKE '000%'""").fetchone()[0]
    if not ultimo:
        return False, "Todavía no llega ningún mensaje real. Revisa el webhook en Meta y escríbele «hola» al número"
    return True, f"Último mensaje real: {base.local(ultimo):%d-%m a las %H:%M}"


async def _panel(_cliente) -> tuple[bool, str]:
    return bool(config.PANEL_URL), f"{config.PANEL_URL}/panel" if config.PANEL_URL else "Falta PANEL_URL o generar el dominio"


async def _datos(_cliente) -> tuple[bool, str]:
    if os.getenv("RAILWAY_ENVIRONMENT_ID") and not os.getenv("RAILWAY_VOLUME_MOUNT_PATH"):
        return False, "No hay volumen en /data: todo se borra en cada publicación"
    return True, "Se guardan entre publicaciones" if os.getenv("RAILWAY_VOLUME_MOUNT_PATH") else f"En {config.DB_PATH}"


async def revisar() -> str:
    lineas = []
    async with httpx.AsyncClient(timeout=20) as cliente:
        for nombre, prueba in (("WhatsApp (enviar)", _meta), ("WhatsApp (recibir)", _mensajes), ("Claude", _claude),
                               ("Audios", _audios), ("Panel", _panel), ("Datos", _datos)):
            try:
                bien, texto = await prueba(cliente)
            except Exception as e:  # el detalle del error podría traer una clave
                bien, texto = False, f"No se pudo revisar ({type(e).__name__})"
            lineas.append(f"{'OK   ' if bien else 'FALTA'}  {nombre}: {texto}")
    return "\n".join(lineas) + "\n"
