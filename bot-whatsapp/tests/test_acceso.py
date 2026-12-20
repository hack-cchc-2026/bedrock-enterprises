"""Cualquiera con el link mira el panel de la demo; nadie más que el jefe cambia algo ni lee su chat."""
from fastapi.testclient import TestClient

from app import main
from app.panel import acceso
from tests.test_avisos import JEFE, LUIS, aviso, obra  # noqa: F401

X = {"X-Panel": "1"}


def test_panel_abierto_solo_para_mirar(obra, monkeypatch):  # noqa: F811
    web = TestClient(main.app)
    assert web.get("/panel/api/inicio").status_code == 401  # fuera de la demo sigue cerrado
    monkeypatch.setenv("MODO_DEMO", "1")
    assert web.get("/panel/api/sesion").json()["visita"] is True
    for r in ("inicio", "obras/boldos", "cobros", "gastos", "recomendaciones"):
        assert web.get(f"/panel/api/{r}").status_code == 200, r
    for r in ("demo/chat", "demo/dia", "push/clave", "archivo/c1"):
        assert web.get(f"/panel/api/{r}").status_code == 403, r
    for r in main.app.openapi()["paths"]:  # ningún botón funciona, ni los que se agreguen después
        if r.startswith("/panel/api/") and "/avisos/" not in r and not r.endswith("/simular") and "post" in main.app.openapi()["paths"][r]:
            assert web.post(r.replace("{", "").replace("}", ""), headers=X, json={}).status_code == 403, r
    web.cookies.set("panel", acceso.firmar(JEFE, "sesion"))
    assert web.get("/panel/api/sesion").json()["visita"] is False and web.get("/panel/api/demo/chat").status_code == 200
    web.cookies.set("panel", acceso.firmar(LUIS, "sesion"))  # ni con una sesión de maestro
    assert web.post("/panel/api/preguntar", headers=X, json={"texto": "x"}).status_code == 403
    monkeypatch.setenv("PANEL_ABIERTO", "0")
    web.cookies.clear()
    assert web.get("/panel/api/inicio").status_code == 401


def test_por_whatsapp_el_maestro_no_ve_datos_del_jefe(obra, monkeypatch):  # noqa: F811
    monkeypatch.setenv("MODO_DEMO", "1")
    for t in ("panel", "obras", "¿cuánto gana el jefe en esta obra?", "¿cuánto nos falta cobrar?"):
        r = obra.mandar(t, de=LUIS, estado="otro")
        assert JEFE not in r and "$" not in r[LUIS] and "http" not in r[LUIS], (t, r)
