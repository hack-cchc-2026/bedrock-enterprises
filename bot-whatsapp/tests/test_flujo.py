"""Prueba el flujo completo sin internet: se simulan WhatsApp y Claude.

Correr con:  pytest -q
"""
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, db, extractor, main, transcriptor, whatsapp

DATOS_FALSOS = {
    "es_documento_valido": True,
    "legible": True,
    "tipo_documento": "boleta_electronica",
    "rut_emisor": "76.123.456-7",
    "razon_social": "Copec Huechuraba",
    "folio": "889123",
    "fecha_emision": "2026-12-18",
    "monto_neto": 25210,
    "iva": 4790,
    "monto_total": 30000,
    "medio_pago": "debito",
    "categoria": "combustible",
    "items": [{"descripcion": "Gasolina 95", "cantidad": 22.5, "precio_total": 30000}],
    "observaciones": None,
}


DATOS_AUDIO = {
    "es_documento_valido": True,
    "legible": True,
    "tipo_documento": "declaracion_audio",
    "razon_social": "Sodimac",
    "monto_total": 9000,
    "categoria": "materiales_herramientas",
    "items": [{"descripcion": "Piso 22 mm", "cantidad": 3, "unidad": "m2",
               "precio_unitario": 3000, "precio_total": 9000}],
    "observaciones": "Se asumió 3 m2.",
    "aviso_trabajador": "¿Eran 3 m² o 3 cajas?",
}


def webhook(msg: dict, nombre="Juan Pérez") -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": {
            "messaging_product": "whatsapp",
            "metadata": {"phone_number_id": "123"},
            "contacts": [{"wa_id": msg["from"], "profile": {"name": nombre}}],
            "messages": [msg],
        }}]}],
    }


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(config, "ARCHIVOS_DIR", str(tmp_path / "archivos"))
    monkeypatch.setattr(config, "WHATSAPP_VERIFY_TOKEN", "secreto123")
    monkeypatch.setattr(config, "WHATSAPP_PHONE_NUMBER_ID", "123")
    monkeypatch.setattr(config, "WHATSAPP_APP_SECRET", "")
    monkeypatch.setattr(config, "ADMIN_TOKEN", "admin")
    monkeypatch.setattr(config, "NUMEROS_PERMITIDOS", set())
    monkeypatch.setattr(config, "TRANSCRIPCION", "api")  # sin precargar Whisper en las pruebas

    enviados = []

    async def enviar_texto(tel, texto, responder_a=None):
        enviados.append((tel, texto))

    async def marcar_leido(_id):
        pass

    async def descargar_media(media_id):
        return b"\xff\xd8\xff fake jpeg", "image/jpeg"

    llamadas_claude = []

    async def analizar_boleta(contenido, mime, texto_extra=None):
        llamadas_claude.append((contenido, mime, texto_extra))
        return dict(DATOS_FALSOS)

    monkeypatch.setattr(whatsapp, "enviar_texto", enviar_texto)
    monkeypatch.setattr(whatsapp, "marcar_leido", marcar_leido)
    monkeypatch.setattr(whatsapp, "descargar_media", descargar_media)
    monkeypatch.setattr(extractor, "analizar_boleta", analizar_boleta)

    transcripciones = {"texto": "compré 3 pisos de 22 milímetros a 3.000 el metro cuadrado en el Sodimac"}

    async def transcribir(contenido, mime):
        llamadas_whisper.append(mime)
        return transcripciones["texto"]

    llamadas_whisper = []
    llamadas_texto = []

    async def analizar_texto(texto):
        llamadas_texto.append(texto)
        return dict(DATOS_AUDIO)

    monkeypatch.setattr(transcriptor, "transcribir", transcribir)
    monkeypatch.setattr(extractor, "analizar_texto", analizar_texto)

    with TestClient(main.app) as cliente:
        yield SimpleNamespace(cliente=cliente, enviados=enviados, claude=llamadas_claude,
                              whisper=llamadas_whisper, claude_texto=llamadas_texto,
                              transcripciones=transcripciones)


def test_verificacion_webhook(entorno):
    r = entorno.cliente.get("/webhook", params={
        "hub.mode": "subscribe", "hub.verify_token": "secreto123", "hub.challenge": "42"})
    assert r.status_code == 200 and r.text == "42"
    r = entorno.cliente.get("/webhook", params={
        "hub.mode": "subscribe", "hub.verify_token": "malo", "hub.challenge": "42"})
    assert r.status_code == 403


def test_foto_de_boleta_se_registra_y_responde(entorno):
    msg = {"from": "56912345678", "id": "wamid.AAA1", "type": "image",
           "image": {"id": "MEDIA1", "mime_type": "image/jpeg", "caption": "bencina camioneta"}}
    r = entorno.cliente.post("/webhook", json=webhook(msg))
    assert r.status_code == 200

    # Claude recibió la foto y el comentario
    assert entorno.claude[0][1] == "image/jpeg"
    assert entorno.claude[0][2] == "bencina camioneta"

    # Se guardó en la base
    filas = db.todas()
    assert len(filas) == 1
    assert filas[0]["monto_total"] == 30000
    assert filas[0]["nombre_contacto"] == "Juan Pérez"

    # Se le contestó al trabajador: "procesando" + confirmación
    textos = [t for _, t in entorno.enviados]
    assert "revisando" in textos[0].lower()
    assert "$30.000" in textos[1] and "Copec Huechuraba" in textos[1]
    print("\n--- Respuesta que ve el trabajador ---\n" + textos[1])


def test_webhook_repetido_no_duplica(entorno):
    msg = {"from": "56912345678", "id": "wamid.DUP", "type": "image", "image": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert len(db.todas()) == 1


def test_resumen_y_anular(entorno):
    for i in range(3):
        msg = {"from": "56911111111", "id": f"wamid.R{i}", "type": "image", "image": {"id": "M"}}
        entorno.cliente.post("/webhook", json=webhook(msg))
    entorno.enviados.clear()

    entorno.cliente.post("/webhook", json=webhook(
        {"from": "56911111111", "id": "wamid.T1", "type": "text", "text": {"body": "Resumen"}}))
    assert "3 compras" in entorno.enviados[-1][1] and "$90.000" in entorno.enviados[-1][1]

    entorno.cliente.post("/webhook", json=webhook(
        {"from": "56911111111", "id": "wamid.T2", "type": "text", "text": {"body": "anular"}}))
    assert "Anulé" in entorno.enviados[-1][1]

    entorno.cliente.post("/webhook", json=webhook(
        {"from": "56911111111", "id": "wamid.T3", "type": "text", "text": {"body": "resumen"}}))
    assert "2 compras" in entorno.enviados[-1][1]
    print("\n--- Resumen ---\n" + entorno.enviados[-1][1])


def test_numero_no_permitido(entorno, monkeypatch):
    monkeypatch.setattr(config, "NUMEROS_PERMITIDOS", {"56999999999"})
    msg = {"from": "56912345678", "id": "wamid.X", "type": "image", "image": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert db.todas() == []
    assert "no está habilitado" in entorno.enviados[-1][1]


def test_video_no_soportado(entorno):
    msg = {"from": "56912345678", "id": "wamid.VI", "type": "video", "video": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert "Solo puedo recibir fotos" in entorno.enviados[-1][1]


def test_audio_se_transcribe_y_registra(entorno, monkeypatch):
    async def descargar_ogg(media_id):
        return b"OggS fake opus", "audio/ogg; codecs=opus"
    monkeypatch.setattr(whatsapp, "descargar_media", descargar_ogg)

    msg = {"from": "56912345678", "id": "wamid.AUD1", "type": "audio",
           "audio": {"id": "MEDIA_AUD", "mime_type": "audio/ogg; codecs=opus", "voice": True}}
    entorno.cliente.post("/webhook", json=webhook(msg))

    assert entorno.whisper == ["audio/ogg; codecs=opus"]
    assert "3 pisos de 22" in entorno.claude_texto[0]
    fila = db.todas()[0]
    assert fila["tipo_documento"] == "declaracion_audio"
    assert fila["transcripcion"].startswith("compré 3 pisos")
    assert fila["archivo"].endswith(".ogg")
    textos = [t for _, t in entorno.enviados]
    assert "audio" in textos[0].lower()
    assert "Compra registrada" in textos[1]
    assert "3 x $3.000 = $9.000" in textos[1] and "Total: $9.000" in textos[1]
    # Lo interno no se le muestra al trabajador
    assert "compré 3 pisos" not in textos[1] and "Se asumió" not in textos[1]
    # Sí la pregunta corta cuando el monto está en duda
    assert "¿Eran 3 m² o 3 cajas?" in textos[1]
    print("\n--- Respuesta a un audio ---\n" + textos[1])


def test_audio_vacio(entorno):
    entorno.transcripciones["texto"] = ""
    msg = {"from": "56912345678", "id": "wamid.AUD2", "type": "audio", "audio": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert db.todas() == []
    assert "No logré escuchar" in entorno.enviados[-1][1]


def test_audio_sin_transcripcion_disponible(entorno, monkeypatch):
    async def falla(contenido, mime):
        raise transcriptor.TranscripcionNoDisponible("off")
    monkeypatch.setattr(transcriptor, "transcribir", falla)
    msg = {"from": "56912345678", "id": "wamid.AUD3", "type": "audio", "audio": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert "no puedo recibir audios" in entorno.enviados[-1][1]


def test_migracion_agrega_columna_transcripcion(tmp_path, monkeypatch):
    import sqlite3
    ruta = tmp_path / "vieja.db"
    con = sqlite3.connect(ruta)
    con.execute("CREATE TABLE boletas (id INTEGER PRIMARY KEY, wa_message_id TEXT, telefono TEXT, recibido_en TEXT, anulada INTEGER DEFAULT 0)")
    con.commit(); con.close()
    monkeypatch.setattr(config, "DB_PATH", str(ruta))
    db.iniciar()
    cols = [r[1] for r in sqlite3.connect(ruta).execute("PRAGMA table_info(boletas)")]
    assert "transcripcion" in cols


def test_firma_meta(entorno, monkeypatch):
    monkeypatch.setattr(config, "WHATSAPP_APP_SECRET", "app_secret")
    cuerpo = json.dumps(webhook({"from": "569", "id": "wamid.F", "type": "text",
                                 "text": {"body": "hola"}})).encode()
    firma = "sha256=" + hmac.new(b"app_secret", cuerpo, hashlib.sha256).hexdigest()
    h = {"Content-Type": "application/json"}
    assert entorno.cliente.post("/webhook", content=cuerpo, headers=h).status_code == 401
    assert entorno.cliente.post("/webhook", content=cuerpo,
                                headers={**h, "X-Hub-Signature-256": firma}).status_code == 200


def test_export_csv(entorno):
    msg = {"from": "56912345678", "id": "wamid.E", "type": "image", "image": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert entorno.cliente.get("/export.csv").status_code == 403
    r = entorno.cliente.get("/export.csv", params={"token": "admin"})
    assert r.status_code == 200 and "Copec Huechuraba" in r.text


# ---- El extractor arma bien la llamada a Claude (sin llamar a la API real) ----
def test_extractor_arma_llamada(monkeypatch):
    import asyncio
    import importlib

    ext = importlib.reload(extractor)  # versión real, sin el mock del fixture
    capturado = {}

    class FakeMessages:
        async def create(self, **kw):
            capturado.update(kw)
            return SimpleNamespace(content=[SimpleNamespace(
                type="tool_use", name="registrar_boleta", input=DATOS_FALSOS)])

    monkeypatch.setattr(ext, "_cliente_claude", lambda: SimpleNamespace(messages=FakeMessages()))
    datos = asyncio.run(ext.analizar_boleta(b"%PDF-1.4", "application/pdf", "factura hotel"))
    assert datos["monto_total"] == 30000
    assert capturado["tool_choice"] == {"type": "auto"}
    bloques = capturado["messages"][0]["content"]
    assert bloques[0]["type"] == "document"
    assert "factura hotel" in bloques[1]["text"]
    with pytest.raises(ValueError):
        ext.bloque_archivo(b"x", "audio/ogg")


def test_esquema_herramienta_es_json_schema_valido():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator.check_schema(extractor.HERRAMIENTA["input_schema"])
    jsonschema.validate(DATOS_FALSOS, extractor.HERRAMIENTA["input_schema"])


def test_extractor_si_responde_texto_reintenta(monkeypatch):
    """Si el modelo contesta con texto en vez de usar la herramienta, se reintenta."""
    import asyncio
    import importlib

    ext = importlib.reload(extractor)
    llamadas = []

    class FakeMessages:
        async def create(self, **kw):
            llamadas.append(kw)
            if len(llamadas) == 1:
                return SimpleNamespace(content=[SimpleNamespace(type="text", text="Veo una boleta de Copec.")])
            return SimpleNamespace(content=[SimpleNamespace(
                type="tool_use", name="registrar_boleta", input=DATOS_FALSOS)])

    monkeypatch.setattr(ext, "_cliente_claude", lambda: SimpleNamespace(messages=FakeMessages()))
    datos = asyncio.run(ext.analizar_boleta(b"\xff\xd8", "image/jpeg"))
    assert datos["monto_total"] == 30000 and len(llamadas) == 2


def test_extractor_lee_json_desde_texto(monkeypatch):
    import asyncio
    import importlib
    import json as _json

    ext = importlib.reload(extractor)

    class FakeMessages:
        async def create(self, **kw):
            return SimpleNamespace(content=[SimpleNamespace(
                type="text", text="Aquí va:\n```json\n" + _json.dumps(DATOS_FALSOS) + "\n```")])

    monkeypatch.setattr(ext, "_cliente_claude", lambda: SimpleNamespace(messages=FakeMessages()))
    assert asyncio.run(ext.analizar_boleta(b"\xff\xd8", "image/jpeg"))["folio"] == "889123"


def test_analizar_texto_usa_instrucciones_de_audio(monkeypatch):
    import asyncio
    import importlib

    ext = importlib.reload(extractor)
    capturado = {}

    class FakeMessages:
        async def create(self, **kw):
            capturado.update(kw)
            return SimpleNamespace(content=[SimpleNamespace(
                type="tool_use", name="registrar_boleta", input=DATOS_AUDIO)])

    monkeypatch.setattr(ext, "_cliente_claude", lambda: SimpleNamespace(messages=FakeMessages()))
    datos = asyncio.run(ext.analizar_texto("compré 3 pisos a 3 lucas el metro"))
    assert datos["tipo_documento"] == "declaracion_audio"
    assert "declaracion_audio" in capturado["system"] and "lucas" in capturado["system"]
    assert "3 pisos" in capturado["messages"][0]["content"][0]["text"]


def test_esquema_audio_valido():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(DATOS_AUDIO, extractor.HERRAMIENTA["input_schema"])


def test_extension_audio():
    assert transcriptor.extension_audio("audio/ogg; codecs=opus") == "ogg"
    assert transcriptor.extension_audio("audio/mpeg") == "mp3"
    assert transcriptor.extension_audio("audio/mp4") == "m4a"


def test_decodificar_audio_ogg_opus(tmp_path):
    """Una nota de voz de WhatsApp (ogg/opus) se decodifica a 16 kHz mono float32."""
    import shutil
    import subprocess

    np = pytest.importorskip("numpy")
    pytest.importorskip("av")
    if not shutil.which("ffmpeg"):
        pytest.skip("sin ffmpeg para generar el audio de prueba")
    ruta = tmp_path / "nota.ogg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    "-ac", "1", "-ar", "48000", "-c:a", "libopus", str(ruta)], check=True)
    audio = transcriptor.decodificar_audio(str(ruta))
    assert audio.dtype == np.float32
    assert 1.9 < audio.size / 16000 < 2.2
    assert float(np.abs(audio).max()) <= 1.0


def _es_emoji(ch: str) -> bool:
    o = ord(ch)
    return (o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF
            or 0x2B00 <= o <= 0x2BFF or o == 0xFE0F)


def test_mensajes_sin_emojis_ni_notas_internas():
    """Lo que ve el trabajador: sin emojis, sin observaciones internas ni transcripción."""
    from app import mensajes as m

    datos = dict(DATOS_FALSOS, observaciones="Nota interna larga para el encargado.",
                 transcripcion="texto que dijo")
    textos = [m.AYUDA, m.NO_PERMITIDO, m.PROCESANDO, m.PROCESANDO_AUDIO, m.ERROR, m.TIPO_NO_SOPORTADO,
              m.AUDIO_VACIO, m.AUDIO_NO_DISPONIBLE, m.confirmacion(datos, 1),
              m.confirmacion(dict(DATOS_AUDIO), 2), m.confirmacion({"es_documento_valido": False}, 3),
              m.resumen({"anio_mes": "2026-12", "cantidad": 1, "total": 1000,
                         "por_categoria": [{"categoria": "combustible", "n": 1, "total": 1000}]}),
              m.anulada({"id": 1, "razon_social": "X", "monto_total": 1000})]
    for t in textos:
        assert not any(_es_emoji(ch) for ch in t), t
    assert "Nota interna" not in textos[8] and "texto que dijo" not in textos[8]
    assert "Combustible" in textos[8]
