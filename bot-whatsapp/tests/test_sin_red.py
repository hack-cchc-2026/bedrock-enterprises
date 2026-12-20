"""La demo no sale a internet ni gasta saldo de la IA en ninguno de sus pasos, haya clave o no."""
import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, extractor, main
from app.panel import acceso, simular


@pytest.mark.parametrize("clave", ["", "sk-prueba"])
def test_la_demo_no_llama_a_nadie(clave, tmp_path, monkeypatch):
    for k, x in dict(DB_PATH=str(tmp_path / "d.db"), ARCHIVOS_DIR=str(tmp_path), ANTHROPIC_API_KEY=clave, WHATSAPP_TOKEN="",
                     WHATSAPP_APP_SECRET="x", NUMEROS_PERMITIDOS=set(), TRANSCRIPCION="off").items():
        monkeypatch.setattr(config, k, x)
    monkeypatch.setenv("MODO_DEMO", "1")
    monkeypatch.setenv("DEMO_EQUIPO", "")
    monkeypatch.setenv("DEMO_JEFE", "56911111111")  # ni siquiera con un jefe de teléfono real
    intentos = []

    async def red(_self, pedido, **_k):
        intentos.append(str(pedido.url))
        raise httpx.ConnectError("sin red")

    monkeypatch.setattr(httpx.AsyncClient, "send", red)
    monkeypatch.setattr(extractor, "_cliente_claude", lambda: intentos.append("claude") or 1 / 0)
    with TestClient(main.app) as web:
        web.cookies.set("panel", acceso.firmar("00000000001", "sesion"))
        for _ in simular.pasos():
            assert web.post("/panel/api/demo/dia", headers={"X-Panel": "1"}).status_code == 200
        for cual in ("buena", "foto", "mala", "dudosa"):
            assert web.post(f"/panel/api/demo/noticia/{cual}", headers={"X-Panel": "1"}).status_code == 200
        assert web.get("/panel/api/demo/dia").json()["siguiente"] is None
    assert not intentos
