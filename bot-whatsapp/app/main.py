"""Servidor web que recibe los mensajes de WhatsApp (webhook).

Flujo:
  trabajador manda foto ──► Meta ──POST /webhook──► este servidor
                                                    │ 1. responde 200 al tiro (si no, Meta reintenta)
                                                    │ 2. en segundo plano: descarga la foto
                                                    │ 3. se la pasa a Claude → datos de la boleta
                                                    │ 4. guarda en SQLite
                                                    └─► 5. le contesta al trabajador por WhatsApp
"""
import asyncio
import csv
import hmac
import io
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, StreamingResponse

from . import conexion, config, db, extractor, mensajes, panel, terreno, transcriptor, whatsapp

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # en INFO escribe la URL completa, que puede traer un token
log = logging.getLogger("bot-boletas")

@asynccontextmanager
async def ciclo_de_vida(_app):
    db.iniciar()
    panel.iniciar()
    os.makedirs(config.ARCHIVOS_DIR, exist_ok=True)
    transcriptor.precargar_en_segundo_plano()
    yield


app = FastAPI(title="Bot de boletas por WhatsApp", lifespan=ciclo_de_vida)
panel.montar(app)


@app.get("/")
def salud():
    return {"ok": True}


@app.get("/conexion", response_class=PlainTextResponse)
async def revisar_conexion(token: str = ""):
    """Qué falta para quedar conectado. Uso: https://tu-servidor/conexion?token=EL_ADMIN_TOKEN"""
    if not config.ADMIN_TOKEN or not hmac.compare_digest(token.encode(), config.ADMIN_TOKEN.encode()):
        raise HTTPException(status_code=403)
    return await conexion.revisar()


# ---------------------------------------------------------------------------
# 1) Verificación del webhook: Meta hace un GET una sola vez cuando lo configuras
# ---------------------------------------------------------------------------
@app.get("/webhook")
def verificar(
    modo: str = Query(None, alias="hub.mode"),
    token: str = Query(None, alias="hub.verify_token"),
    desafio: str = Query(None, alias="hub.challenge"),
):
    if modo == "subscribe" and token == config.WHATSAPP_VERIFY_TOKEN and desafio:
        return PlainTextResponse(desafio)
    raise HTTPException(status_code=403, detail="Token de verificación incorrecto")


# ---------------------------------------------------------------------------
# 2) Recepción de mensajes
# ---------------------------------------------------------------------------
@app.post("/webhook")
async def recibir(request: Request, tareas: BackgroundTasks):
    cuerpo = await request.body()
    if not whatsapp.firma_valida(cuerpo, request.headers.get("X-Hub-Signature-256")):
        log.warning("Llegó un mensaje con firma inválida: revisa WHATSAPP_APP_SECRET")
        raise HTTPException(status_code=401, detail="Firma inválida")

    payload = await request.json()
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            valor = change.get("value", {})
            receptor = valor.get("metadata", {}).get("phone_number_id")
            if config.WHATSAPP_PHONE_NUMBER_ID and receptor != config.WHATSAPP_PHONE_NUMBER_ID:
                continue
            nombres = {c["wa_id"]: c.get("profile", {}).get("name") for c in valor.get("contacts", [])}
            for msg in valor.get("messages", []):  # "statuses" (entregado/leído) se ignoran
                with db.conexion() as con:
                    if not db.marcar_visto(con, msg["id"]):
                        continue
                    terreno.encolar(con, msg)
                    panel.registrar_entrada(con, msg)
                tareas.add_task(procesar_mensaje, msg, nombres.get(msg["from"]))
    return {"ok": True}


async def procesar_mensaje(msg: dict, nombre: str | None):
    try:
        await _procesar_mensaje(msg, nombre)
    finally:
        # Una foto puede traer también un avance. Agrupar incluso si falló la respuesta a Meta.
        try:
            from .panel import push
            await asyncio.to_thread(push.notificar, msg["id"])
        except Exception:
            log.exception("No se pudo procesar el aviso web")


async def _procesar_mensaje(msg: dict, nombre: str | None):
    telefono = msg["from"]
    msg_id = msg["id"]
    tipo = msg.get("type")

    try:
        await whatsapp.marcar_leido(msg_id)
    except Exception:  # no es crítico
        log.warning("No se pudo marcar como leído %s", msg_id)

    if config.NUMEROS_PERMITIDOS and telefono not in config.NUMEROS_PERMITIDOS:
        await whatsapp.enviar_texto(telefono, mensajes.NO_PERMITIDO)
        return

    # --- El dueño tocó un botón o una obra de la lista ---
    if tipo == "interactive":
        tocado = msg["interactive"].get("button_reply") or msg["interactive"].get("list_reply") or {}
        await enviar_menu(telefono, await panel.toco(telefono, tocado.get("id", "")) or {"texto": mensajes.AYUDA})
        return

    # --- Comandos de texto ---
    if tipo == "text":
        if opciones := panel.menu(telefono, msg["text"]["body"]):
            await enviar_menu(telefono, opciones)
            return
        texto = msg["text"]["body"].strip().lower()
        if texto == "resumen":
            await whatsapp.enviar_texto(telefono, mensajes.resumen(db.resumen_mes(telefono)))
        elif texto == "anular":
            await whatsapp.enviar_texto(
                telefono, panel.anular_imprevisto(telefono) or mensajes.anulada(db.anular_ultima(telefono)))
        else:
            clase = await panel.clase(telefono, msg_id, msg["text"]["body"], escrito=True)
            if clase != "obra" and await compra_escrita(msg, nombre):
                if clase == "compra":
                    panel.no_es_reporte(msg_id)
                    return
            await atender_obra(msg)
        return

    # --- Audio: el trabajador dicta la compra ---
    if tipo == "audio":
        await procesar_audio(msg, nombre)
        return

    # --- Foto o documento (PDF / imagen mandada como archivo) ---
    if tipo == "image":
        media = msg["image"]
    elif tipo == "document":
        media = msg["document"]
    else:
        await whatsapp.enviar_texto(telefono, mensajes.TIPO_NO_SOPORTADO)
        return

    comentario = media.get("caption")
    de_avance = tipo == "image" and panel.foto_de_avance(telefono, comentario)
    if not de_avance:
        await whatsapp.enviar_texto(telefono, mensajes.PROCESANDO_FOTO if tipo == "image" and panel.en_obra(telefono)
                                    else mensajes.PROCESANDO, responder_a=msg_id)
    try:
        contenido, mime = await whatsapp.descargar_media(media["id"])
        archivo = _guardar_archivo(telefono, msg_id, contenido, mime)
        datos = {} if de_avance else await extractor.analizar_boleta(contenido, mime, comentario)
    except ValueError:
        await whatsapp.enviar_texto(telefono, mensajes.TIPO_NO_SOPORTADO, responder_a=msg_id)
        return
    except Exception:
        log.exception("Error procesando %s", msg_id)
        await whatsapp.enviar_texto(telefono, mensajes.ERROR, responder_a=msg_id)
        return

    # Una foto que no es boleta, de alguien que trabaja en una obra, es de avance
    if de_avance or (tipo == "image" and not datos.get("es_documento_valido") and panel.en_obra(telefono)):
        await whatsapp.enviar_texto(
            telefono, await panel.guardar_evidencia(telefono, msg_id, archivo, comentario or ""), responder_a=msg_id)
        if panel.trae_avance(telefono, comentario):
            await atender_obra(_como_texto(msg, comentario))
        return

    id_boleta = db.guardar_boleta(msg_id, telefono, nombre, archivo, datos)
    log.info("Boleta %s de %s: total=%s", id_boleta, telefono, datos.get("monto_total"))
    nota = panel.anotar_boleta(telefono, id_boleta, comentario)
    await whatsapp.enviar_texto(telefono, mensajes.confirmacion(datos, id_boleta) + nota, responder_a=msg_id)


async def enviar_menu(telefono: str, m: dict):
    await whatsapp.enviar_opciones(telefono, m["texto"], m.get("botones", ()), m.get("lista", ()), m.get("boton", "Elegir"))


async def atender_obra(msg: dict):
    """Reporte, comando o consulta de una obra. Da lo mismo si llegó escrito, dictado o junto a una foto."""
    telefono = msg["from"]
    if respuesta := panel.foto_pendiente(telefono, msg["id"], msg["text"]["body"]):
        await whatsapp.enviar_texto(telefono, respuesta)
        return
    if not await terreno.atender(msg):
        await whatsapp.enviar_texto(telefono, await panel.responder(
            telefono, msg["text"]["body"], (msg.get("context") or {}).get("id")) or mensajes.AYUDA)


def _como_texto(msg: dict, texto: str) -> dict:
    """Pone lo dictado, o el comentario de una foto, en el mismo camino que un mensaje escrito."""
    nuevo = {"id": msg["id"], "from": msg["from"], "type": "text", "text": {"body": texto}}
    if msg.get("context"):
        nuevo["context"] = msg["context"]
    with db.conexion() as con:
        terreno.encolar(con, nuevo)
    return nuevo


async def compra_escrita(msg: dict, nombre: str | None) -> bool:
    """«Compré adhesivo por 40 lucas». False si al leerla resulta que no era una compra: sigue como mensaje de obra."""
    telefono, msg_id, texto = msg["from"], msg["id"], msg["text"]["body"].strip()
    try:
        datos = await extractor.analizar_texto(texto)
    except Exception:
        log.exception("No se pudo leer la compra %s", msg_id)
        return False
    if not datos.get("es_documento_valido"):
        return False
    datos["transcripcion"] = texto
    id_boleta = db.guardar_boleta(msg_id, telefono, nombre, None, datos)
    await whatsapp.enviar_texto(telefono, mensajes.confirmacion(datos, id_boleta) + panel.anotar_boleta(telefono, id_boleta, texto),
                                responder_a=msg_id)
    return True


async def procesar_audio(msg: dict, nombre: str | None):
    """audio → Whisper (texto) → Claude (datos) → respuesta con lo que entendió."""
    telefono, msg_id = msg["from"], msg["id"]
    await whatsapp.enviar_texto(telefono, mensajes.PROCESANDO_AUDIO, responder_a=msg_id)
    try:
        contenido, mime = await whatsapp.descargar_media(msg["audio"]["id"])
        archivo = _guardar_archivo(telefono, msg_id, contenido, mime)
        texto = await transcriptor.transcribir(contenido, mime)
        if not texto:
            await whatsapp.enviar_texto(telefono, mensajes.AUDIO_VACIO, responder_a=msg_id)
            return
        clase = await panel.clase(telefono, msg_id, texto)
        if clase != "compra":
            await atender_obra(_como_texto(msg, texto))
        if clase == "obra":
            return
        datos = await extractor.analizar_texto(texto)
    except transcriptor.TranscripcionNoDisponible as e:
        log.error("Audio no procesado: %s", e)
        await whatsapp.enviar_texto(telefono, mensajes.AUDIO_NO_DISPONIBLE, responder_a=msg_id)
        return
    except Exception:
        log.exception("Error procesando audio %s", msg_id)
        await whatsapp.enviar_texto(telefono, mensajes.ERROR, responder_a=msg_id)
        return

    datos["transcripcion"] = texto
    id_boleta = db.guardar_boleta(msg_id, telefono, nombre, archivo, datos)
    log.info("Audio %s de %s: «%s» total=%s", id_boleta, telefono, texto, datos.get("monto_total"))
    nota = panel.anotar_boleta(telefono, id_boleta, texto)
    await whatsapp.enviar_texto(telefono, mensajes.confirmacion(datos, id_boleta) + nota, responder_a=msg_id)


def _guardar_archivo(telefono: str, msg_id: str, contenido: bytes, mime: str) -> str:
    base = mime.split(";")[0].strip()
    if base.startswith("audio/"):
        ext = transcriptor.extension_audio(base)
    else:
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp",
               "application/pdf": "pdf"}.get(base, "bin")
    carpeta = os.path.join(config.ARCHIVOS_DIR, telefono)
    os.makedirs(carpeta, exist_ok=True)
    nombre = f"{datetime.now():%Y%m%d_%H%M%S}_{msg_id[-10:]}.{ext}".replace("=", "")
    ruta = os.path.join(carpeta, nombre)
    with open(ruta, "wb") as f:
        f.write(contenido)
    return ruta


# ---------------------------------------------------------------------------
# 3) Exportar todo a CSV (para abrir en Excel). Protegido con ADMIN_TOKEN.
#    Uso: https://tu-servidor/export.csv?token=EL_ADMIN_TOKEN
# ---------------------------------------------------------------------------
@app.get("/export.csv")
def exportar(token: str = ""):
    if not config.ADMIN_TOKEN or token != config.ADMIN_TOKEN:
        raise HTTPException(status_code=403)
    filas = db.todas()
    buf = io.StringIO()
    buf.write("\ufeff")  # BOM para que Excel lea bien los tildes
    if filas:
        w = csv.DictWriter(buf, fieldnames=list(filas[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(filas)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=boletas.csv"},
    )
