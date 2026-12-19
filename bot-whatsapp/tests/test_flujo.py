"""Prueba el flujo completo sin internet: se simulan WhatsApp y Claude.

Correr con:  pytest -q
"""
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, db, extractor, main, whatsapp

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
    monkeypatch.setattr(config, "WHATSAPP_APP_SECRET", "")
    monkeypatch.setattr(config, "ADMIN_TOKEN", "admin")
    monkeypatch.setattr(config, "NUMEROS_PERMITIDOS", set())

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

    with TestClient(main.app) as cliente:
        yield SimpleNamespace(cliente=cliente, enviados=enviados, claude=llamadas_claude)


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
    assert "revisando" in textos[0]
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
    assert "3 boletas" in entorno.enviados[-1][1] and "$90.000" in entorno.enviados[-1][1]

    entorno.cliente.post("/webhook", json=webhook(
        {"from": "56911111111", "id": "wamid.T2", "type": "text", "text": {"body": "anular"}}))
    assert "Anulé" in entorno.enviados[-1][1]

    entorno.cliente.post("/webhook", json=webhook(
        {"from": "56911111111", "id": "wamid.T3", "type": "text", "text": {"body": "resumen"}}))
    assert "2 boletas" in entorno.enviados[-1][1]
    print("\n--- Resumen ---\n" + entorno.enviados[-1][1])


def test_numero_no_permitido(entorno, monkeypatch):
    monkeypatch.setattr(config, "NUMEROS_PERMITIDOS", {"56999999999"})
    msg = {"from": "56912345678", "id": "wamid.X", "type": "image", "image": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert db.todas() == []
    assert "no está habilitado" in entorno.enviados[-1][1]


def test_audio_no_soportado(entorno):
    msg = {"from": "56912345678", "id": "wamid.AU", "type": "audio", "audio": {"id": "M"}}
    entorno.cliente.post("/webhook", json=webhook(msg))
    assert "Solo puedo leer" in entorno.enviados[-1][1]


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
