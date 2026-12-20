"""Los casos difíciles que debe resolver el agente. La IA está simulada; aquí se prueba que el código haga lo correcto con lo que lee."""
from app import db
from tests.test_avisos import JEFE, LUIS, ROSA, obra  # noqa: F401

COMPRA = dict(es_documento_valido=True, legible=True, tipo_documento="declaracion_audio", monto_total=40000, categoria="materiales_herramientas")


def pct(obra, lote):  # noqa: F811
    return next(d for d in obra.obra().departamentos if d.lote == lote).pct


def gastos():
    with db.conexion() as con:
        return [f[0] for f in con.execute("SELECT monto_total FROM boletas WHERE transcripcion LIKE '%40 lucas%'")]


def test_me_equivoque_era_el_otro(obra):  # noqa: F811
    obra.mandar("el 202 va en 40%", avances=[("202", 40)])
    obra.mandar("Terminamos el 202", avances=[("202", 100)])
    r = obra.mandar("me equivoqué, era el 204", avances=[("202", 40), ("204", 100)], corrige=True)
    assert "«Terminamos el 202» (202 pasó de 40% a 100%)" in obra.sistemas[-1]  # la IA sabe qué está corrigiendo
    assert (pct(obra, "202"), pct(obra, "204")) == (40, 100) and "204: terminado" in r[LUIS] and JEFE in r
    with db.conexion() as con:  # queda el rastro de los tres mensajes
        assert [f[0] for f in con.execute("SELECT incremento FROM reportes WHERE telefono=? AND motivo='' ORDER BY rowid DESC LIMIT 2", (LUIS,))] \
            == [3800 - 2160, 2160]


def test_nadie_corrige_lo_de_otro_ni_lo_que_ya_se_reviso(obra):  # noqa: F811
    obra.mandar("Terminamos el 202", avances=[("202", 100)])
    obra.mandar("me equivoqué, era el 204", avances=[("202", 0), ("204", 100)], corrige=True, de=ROSA)
    assert (pct(obra, "202"), pct(obra, "204")) == (100, 0)  # todo o nada
    obra.mandar("validar boldos 202 acta-9", de=JEFE)
    obra.mandar("me equivoqué, era el 204", avances=[("202", 0), ("204", 100)], corrige=True)
    assert (pct(obra, "202"), pct(obra, "204")) == (100, 0)


def test_una_compra_escrita_se_registra(obra):  # noqa: F811
    r = obra.mandar("Compré adhesivo por 40 lucas", clase="compra", compra=COMPRA)
    assert gastos() == [40000] and "Compra registrada" in r[LUIS]
    with db.conexion() as con:  # y no queda como un reporte de avance a medias
        assert con.execute("SELECT motivo FROM reportes ORDER BY rowid DESC LIMIT 1").fetchone()[0] == "Fuera de alcance"


def test_compra_y_avance_en_el_mismo_mensaje(obra):  # noqa: F811
    obra.mandar("Compré adhesivo por 40 lucas y terminamos el 202", avances=[("202", 100)], clase="ambas", compra=COMPRA, decide=("anotar", ""))
    assert gastos() == [40000] and pct(obra, "202") == 100


def test_lo_que_hay_que_comprar_no_es_un_gasto(obra):  # noqa: F811
    obra.mandar("hay que comprar adhesivo, como 40 lucas", estado="otro", clase="obra", compra=COMPRA)
    assert not gastos()
    obra.mandar("me pagaron 40 lucas", estado="otro", clase="compra", compra=COMPRA | {"es_documento_valido": False})
    assert not gastos()


def test_si_la_ia_se_cae_el_mensaje_no_se_pierde(obra, monkeypatch):  # noqa: F811
    import asyncio
    from app import config, obras, terreno
    leer = terreno.interpretar

    async def caida(*_):
        raise RuntimeError("credit balance is too low")

    monkeypatch.setattr(terreno, "interpretar", caida)
    r = obra.mandar("Terminamos el 202", avances=[("202", 100)], decide=("anotar", ""))
    assert "lo guardé" in r[LUIS] and "No me quedó claro" not in r[LUIS] and "«Terminamos el 202»" in r[JEFE] and pct(obra, "202") == 0
    n = len(obra.salidas)
    asyncio.run(terreno.reintentar())  # sigue caída: no molesta a nadie
    assert len(obra.salidas) == n and len(obras.sin_leer()) == 1
    monkeypatch.setattr(terreno, "interpretar", leer)
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "prueba")
    asyncio.run(terreno.reintentar())
    assert pct(obra, "202") == 100 and not obras.sin_leer() and "202: terminado" in dict(obra.salidas[n:])[LUIS]
