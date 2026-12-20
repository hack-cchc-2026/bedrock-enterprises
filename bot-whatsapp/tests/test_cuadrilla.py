"""La estimación sale de lo que el dueño espera de cada maestro."""
from datetime import date

import pytest
from fastapi import HTTPException

from app import config, db
from app.panel import acciones, base, datos, sembrar

JEFE = sembrar.JUAN


@pytest.fixture(autouse=True)
def demo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("DEMO_EQUIPO", raising=False)
    monkeypatch.setattr(base, "hoy", lambda: date(2026, 12, 19))
    db.iniciar()
    base.iniciar()
    sembrar.sembrar()


def test_cambiar_a_un_maestro_mueve_la_fecha():
    c = datos.obra(JEFE, "boldos").cuadrilla
    assert c.m2_dia == 20 and c.termino == date(2027, 1, 5)  # 222,76 m² a 20 por día: 12 días hábiles
    rosa = next(p for p in c.personas if p.nombre == "Rosa Muñoz")
    acciones.rendimiento(JEFE, "boldos", rosa.id, 0)
    c = datos.obra(JEFE, "boldos").cuadrilla
    assert c.m2_dia == 10 and c.termino == date(2027, 1, 20)
    sembrar.sumar_equipo()  # un reinicio del servicio no pisa lo que puso el dueño
    assert datos.obra(JEFE, "boldos").cuadrilla.m2_dia == 10


def test_no_se_cambia_a_alguien_de_otra_obra_ni_lo_hace_un_maestro():
    hector = datos.obra(JEFE, "central").cuadrilla.personas[0]
    for quien, obra in ((JEFE, "boldos"), (sembrar.LUIS, "central")):
        with pytest.raises(HTTPException) as e:
            acciones.rendimiento(quien, obra, hector.id, 5)
        assert e.value.status_code == 404
    assert "0000000" not in datos.obra(JEFE, "central").cuadrilla.model_dump_json()
