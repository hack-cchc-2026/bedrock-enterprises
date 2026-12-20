"""Recomendar, aplicar y deshacer un movimiento entre obras, por WhatsApp."""
from datetime import date

import pytest

from app import db, obras
from app.panel import base, consultas, datos, estimacion, recomendar, sembrar
from tests.test_avisos import JEFE, LUIS, PISO3, aviso, obra  # noqa: F401

TODO = ["202", "204", *PISO3]


def ganancias():
    return {c: datos.obra(JEFE, c).estimacion.dinero.utilidad for c in sembrar.FICHAS}


def parar(o):
    """Los Boldos queda sin ninguna zona hasta el miércoles; Los Aromos va tarde y con multa."""
    return o.mandar("Nos cerraron los pisos 2 y 3 hasta el miércoles", aviso("cancha", departamentos=TODO, hasta="2026-12-23"))


def test_el_aviso_trae_la_medida_y_se_aplica_con_un_toque(obra):  # noqa: F811
    antes = ganancias()
    r = parar(obra)[JEFE]
    con_parada = ganancias()
    assert "💡 Mueve a" in r and "a Los Aromos" in r and len(r) < 420
    assert obra.botones[JEFE][0].startswith("hacer:") and len(obra.botones[JEFE]) == 3
    hacer = obra.botones[JEFE][0]
    r = obra.mandar("x", de=JEFE, toca=hacer)[JEFE]
    assert "*Cambio hecho*" in r
    ahora = ganancias()
    assert sum(ahora.values()) > sum(con_parada.values()) and ahora["central"] == antes["central"]
    avisar, anular = obra.botones[JEFE]
    r = obra.mandar("x", de=JEFE, toca=avisar)
    assert "Tu jefe te pide trabajar en *Los Aromos*" in r[LUIS] and "$" not in r[LUIS]
    assert "ya no está disponible" in obra.mandar("x", de=JEFE, toca=hacer)[JEFE]  # dos toques no lo hacen dos veces
    obra.mandar("x", de=JEFE, toca=anular)
    assert ganancias() == con_parada


def test_lo_prometido_es_lo_que_pasa(obra):  # noqa: F811
    parar(obra)
    antes, r = ganancias(), recomendar.recomendar(JEFE)[0]
    recomendar.aplicar(JEFE, r.id)
    assert sum(ganancias().values()) - sum(antes.values()) == pytest.approx(r.mejora, abs=2)


def test_quien_se_movio_reporta_en_la_obra_donde_esta(obra, monkeypatch):  # noqa: F811
    parar(obra)
    r = next(x for x in recomendar.recomendar(JEFE) if x.tipo == "mover")
    recomendar.aplicar(JEFE, r.id)
    assert [p.codigo for p in obras.asignaciones(LUIS, "maestro")] == ["boldos"]
    monkeypatch.setattr(base, "hoy", lambda: date(2026, 12, 22))
    assert [p.codigo for p in obras.asignaciones(LUIS, "maestro")] == ["aromos"]
    assert "Los Aromos" in obra.mandar("Terminamos el 301", avances=[("301", 100)])[LUIS]
    with db.conexion() as con:
        assert con.execute("SELECT porcentaje FROM lotes WHERE obra='aromos' AND lote='301'").fetchone()[0] == 100
    x = next(i for i in datos.obra(JEFE, "boldos").estimacion.imprevistos if i.titulo.startswith("Luis Soto trabaja en"))
    estimacion.quitar(JEFE, "boldos", int(x.id))  # quitar una mitad quita la otra
    assert not [i for i in datos.obra(JEFE, "aromos").estimacion.imprevistos if "viene de" in i.titulo and "Luis" in i.titulo]


def test_una_propuesta_vieja_no_se_aplica_si_ya_no_conviene(obra):  # noqa: F811
    parar(obra)
    hacer = obra.botones[JEFE][0]
    obra.mandar("Ya nos abrieron todo", aviso("cancha", "cerrar", departamentos=TODO))
    antes = ganancias()
    assert "ya no conviene" in obra.mandar("x", de=JEFE, toca=hacer)[JEFE] and ganancias() == antes


def test_solo_el_dueno_recomienda_y_aplica(obra):  # noqa: F811
    parar(obra)
    hacer, antes = obra.botones[JEFE][0], ganancias()
    for toca in (hacer, "conviene", hacer.replace("hacer", "avisar")):
        assert "$" not in obra.mandar("x", de=LUIS, toca=toca)[LUIS]
    assert ganancias() == antes
    vistas, dueno = consultas.contexto(LUIS)
    assert "recomendar" not in consultas.herramientas(LUIS, vistas, dueno)


def test_pregunta_que_conviene(obra):  # noqa: F811
    r = obra.mandar("¿Qué me conviene?", de=JEFE)[JEFE]
    assert "Los Aromos pierde $" in r and "negociar el precio o el plazo" in r
    parar(obra)
    assert "Mueve a" in obra.mandar("¿Qué me conviene?", de=JEFE)[JEFE]
    with db.conexion() as con:
        con.execute("DELETE FROM parametros_obra")
    assert "necesito saber cuánto le pagas" in obra.mandar("qué me conviene", de=JEFE)[JEFE]


def test_la_pagina_del_aviso(obra):  # noqa: F811
    from fastapi.testclient import TestClient
    from app import main
    r = parar(obra)[JEFE]
    llave = r.rsplit("/panel/aviso/", 1)[1]
    web = TestClient(main.app)  # sin sesión: basta la llave
    a = web.get(f"/panel/api/avisos/{llave}").json()
    assert a["original"].startswith("Nos cerraron") and a["conviene"]["que"].startswith("Mueve a") and a["se_aplica"] and a["se_anula"]
    assert [x["nombre"] for x in a["numeros"]] == ["Ganancia", "Término"] and LUIS not in str(a) and JEFE not in str(a)
    assert web.get("/panel/api/obras/boldos").status_code == 401  # no abre el resto del panel
    for mala in ("x" * 22, "../inicio", llave[:-1]):
        assert web.get(f"/panel/api/avisos/{mala}").status_code in (401, 404)
    assert web.post(f"/panel/api/avisos/{llave}/aplicar").status_code == 403  # falta el encabezado
    antes = ganancias()
    assert web.post(f"/panel/api/avisos/{llave}/aplicar", headers={"X-Panel": "1"}).status_code == 200
    assert sum(ganancias().values()) > sum(antes.values())
    a = web.get(f"/panel/api/avisos/{llave}").json()
    assert a["aplicado"] and not a["se_aplica"]
    assert web.post(f"/panel/api/avisos/{llave}/aplicar", headers={"X-Panel": "1"}).status_code == 404
    with db.conexion() as con:
        con.execute("UPDATE avisos_detalle SET creado_en='2026-12-01T00:00:00+00:00'")
    assert web.get(f"/panel/api/avisos/{llave}").status_code == 404


def test_el_enlace_a_la_obra_no_lleva_a_otro_sitio(obra):  # noqa: F811
    from fastapi.testclient import TestClient
    from app import main
    from app.panel import acceso
    web, t = TestClient(main.app), acceso.firmar(JEFE, "enlace")
    ir = lambda o: web.get("/panel/entrar", params={"t": t, "obra": o}, follow_redirects=False).headers["location"]  # noqa: E731
    assert ir("boldos") == "/panel/obras/boldos" and ir("//malo.cl") == ir("../x") == ir("") == "/panel/"
