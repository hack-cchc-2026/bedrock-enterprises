"""Botones y listas: topes de Meta, y que un aviso nunca se pierda por un botón."""
import asyncio

import httpx
import pytest

from app import config, whatsapp


@pytest.fixture
def meta(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.WHATSAPP_TOKEN", "prueba")
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    llegan, rechaza = [], set()

    class Cliente:
        def __init__(self, **_): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *_): pass

        async def post(self, url, json, headers):
            llegan.append(json)
            return httpx.Response(400 if json["type"] in rechaza else 200, json={"messages": [{"id": "wamid.1"}]})

    monkeypatch.setattr(whatsapp.httpx, "AsyncClient", Cliente)
    return llegan, rechaza


def mandar(*a, **k):
    return asyncio.run(whatsapp.enviar_opciones("56911111111", *a, **k))


def test_formato(meta):
    llegan, _ = meta
    assert mandar("Hola", botones=[("obra:boldos", "Ver obra"), ("anular:1", "Anular")]) == "wamid.1"
    assert [b["reply"]["title"] for b in llegan[0]["interactive"]["action"]["buttons"]] == ["Ver obra", "Anular"]
    mandar("Elige", lista=[(f"obra:{i}", "x" * 40, "y" * 90) for i in range(12)], boton="Elegir obra")
    filas = llegan[1]["interactive"]["action"]["sections"][0]["rows"]
    assert len(filas) == 10 and len(filas[0]["title"]) == 24 and len(filas[0]["description"]) == 72


def test_si_meta_rechaza_los_botones_llega_el_texto(meta):
    llegan, rechaza = meta
    rechaza.add("interactive")
    assert mandar("Aviso", botones=[("a", "A")]) == "wamid.1"
    assert [x["type"] for x in llegan] == ["interactive", "text"]
    rechaza.add("text")
    assert mandar("Aviso", botones=[("a", "A")]) is None


def test_un_aviso_largo_lleva_los_botones_aparte(meta):
    mandar("x" * 1100, botones=[("a", "A")])
    assert [x["type"] for x in meta[0]] == ["text", "interactive"]
