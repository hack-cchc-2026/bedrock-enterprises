"""Cuadrilla, imprevistos y plata, pasando por la base."""
from datetime import date, timedelta

import pytest
from fastapi import HTTPException

from app import config, db
from app.panel import acciones, base, consultas, contrato, datos, estimacion, modelos as m, sembrar

JEFE, HOY = sembrar.JUAN, date(2026, 12, 19)


@pytest.fixture(autouse=True)
def demo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("DEMO_EQUIPO", raising=False)
    monkeypatch.setattr(base, "hoy", lambda: HOY)
    db.iniciar()
    base.iniciar()
    sembrar.sembrar()


def obra(codigo="boldos"):
    return datos.obra(JEFE, codigo)


def test_cambiar_a_un_maestro_mueve_todo_y_sobrevive_a_un_reinicio():
    antes = obra()
    rosa = next(p for p in antes.cuadrilla.personas if p.nombre == "Rosa Muñoz")
    acciones.rendimiento(JEFE, "boldos", rosa.id, m.RendimientoEntrada(m2_dia=0, costo=rosa.costo, pago=rosa.pago))
    sembrar.sumar_equipo()
    ahora = obra()
    assert (antes.cuadrilla.m2_dia, ahora.cuadrilla.m2_dia) == (20, 10)
    assert ahora.estimacion.termino > antes.estimacion.termino


def test_simular_da_lo_mismo_que_anotar_y_se_puede_quitar():
    antes = obra().estimacion
    d = m.ImprevistoEntrada(tipo="parada", desde=date(2026, 12, 21), hasta=date(2026, 12, 23), motivo="Lluvia")
    s = estimacion.simular(JEFE, "boldos", d)
    assert s.dias == 3 and s.plata < 0 and obra().estimacion == antes
    estimacion.anotar(JEFE, "boldos", d)
    ahora = obra().estimacion
    x = next(i for i in ahora.imprevistos if i.motivo == "Lluvia")
    assert (x.dias, x.plata, ahora.termino, ahora.dinero.utilidad) == (s.dias, s.plata, s.despues, s.utilidad)
    assert ahora.dinero.utilidad - antes.dinero.utilidad == s.plata
    estimacion.quitar(JEFE, "boldos", int(x.id))
    assert obra().estimacion == antes


def test_la_cuenta_de_la_ganancia_cuadra():
    for codigo in sembrar.FICHAS:
        d = obra(codigo).estimacion.dinero
        assert d.ingreso - d.mano_obra - d.gastado - d.por_gastar - d.multa == d.utilidad


def test_el_contrato_mueve_la_ganancia():
    antes = obra().estimacion
    contrato.cambiar(JEFE, "boldos", m.CambioEntrada(campo="precio_m2", valor="8000", motivo="Reajuste"))
    ahora = obra().estimacion
    assert ahora.dinero.ingreso == 3570240 and ahora.dinero.plan == antes.dinero.plan
    contrato.cambiar(JEFE, "boldos", m.CambioEntrada(campo="multa", valor="10", motivo="Nueva condición"))
    assert obra().estimacion.dinero.multa > antes.dinero.multa


def test_sin_costos_no_inventa_plata():
    with db.conexion() as con:
        con.execute("DELETE FROM parametros_obra")
    e = obra().estimacion
    assert e.dinero is None and e.faltan and e.termino


def test_una_boleta_mas_grande_que_el_contrato_no_se_cuenta():
    antes = obra().estimacion.dinero.gastado
    with db.conexion() as con:
        con.execute("UPDATE boletas SET monto_total=30150000 WHERE id=(SELECT boleta FROM gasto_obra WHERE obra='boldos' LIMIT 1)")
    e = obra().estimacion
    assert e.avisos and e.dinero.gastado <= antes


@pytest.mark.parametrize("mal", [
    dict(tipo="falta"), dict(tipo="cancha", lotes=["999"]), dict(tipo="rehacer"), dict(tipo="refuerzo", m2=5),
    dict(tipo="parada", hasta=HOY - timedelta(3)), dict(tipo="parada", desde=date(2020, 1, 1))])
def test_rechaza_imprevistos_incompletos(mal):
    with pytest.raises(HTTPException) as e:
        estimacion.anotar(JEFE, "boldos", m.ImprevistoEntrada(**{"desde": HOY, **mal}))
    assert e.value.status_code == 422


def test_solo_el_dueno_ve_plata_y_cambia():
    hector = obra("central").cuadrilla.personas[0]
    for quien, codigo in ((JEFE, "boldos"), (sembrar.LUIS, "central")):
        with pytest.raises(HTTPException):
            acciones.rendimiento(quien, codigo, hector.id, m.RendimientoEntrada(m2_dia=5, costo=1))
    with pytest.raises(HTTPException):
        estimacion.anotar(sembrar.LUIS, "boldos", m.ImprevistoEntrada(tipo="parada", desde=HOY))
    vistas, dueno = consultas.contexto(sembrar.LUIS)
    assert "ganancia" not in consultas.herramientas(sembrar.LUIS, vistas, dueno)
    assert "$" not in consultas._plazo(vistas[0], False)
    assert "0000000" not in obra().model_dump_json(include={"cuadrilla", "estimacion"})


def test_una_base_de_la_version_anterior_se_actualiza():
    with db.conexion() as con:
        con.executescript("""DROP TABLE rendimientos; DROP TABLE parametros_obra; DROP TABLE imprevistos;
            CREATE TABLE rendimientos (obra TEXT NOT NULL REFERENCES obras, telefono TEXT NOT NULL, m2_dia REAL NOT NULL,
                                       PRIMARY KEY (obra, telefono));
            INSERT INTO rendimientos VALUES ('boldos', '00000000002', 12);
            UPDATE contratos SET condiciones=json_set(condiciones, '$.multa', '1 por mil del contrato por cada día de atraso')""")
    base.iniciar()
    sembrar.sumar_equipo()
    o = obra()
    assert o.estimacion.dinero and next(p for p in o.cuadrilla.personas if p.nombre == "Luis Soto").m2_dia == 12
    assert next(c.dato for c in o.contrato.versiones[0].condiciones if c.campo == "multa") == "1.0"
