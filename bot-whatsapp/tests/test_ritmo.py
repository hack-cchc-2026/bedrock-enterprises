"""La fecha estimada sale de lo que la cuadrilla ya hizo."""
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from app.panel import base, datos


def calcular(monkeypatch, reportes, hoy, hecho, faltan, termino=date(2026, 12, 31)):
    monkeypatch.setattr(base, "hoy", lambda: hoy)
    monkeypatch.setattr(datos, "reportes", lambda _: [
        {"recibido": datetime(2026, 12, d, 12, tzinfo=base.TZ).isoformat(), "incremento": x * 100} for d, x in reportes])
    return datos.ritmo(SimpleNamespace(codigo="x", inicio=date(2026, 12, 7), termino=termino,
                                       resumen={"instalado_m2": hecho}, faltan=faltan))


def test_los_dias_parados_corren_la_fecha(monkeypatch):
    # Lunes 7 a viernes 11: 10 m² diarios. Quedan 50: otra semana de lunes a viernes.
    r = calcular(monkeypatch, [(d, 10) for d in range(7, 12)], date(2026, 12, 12), 50, 50, date(2026, 12, 18))
    assert (r.m2_dia, r.termino, r.desfase) == (10, date(2026, 12, 18), 0)
    # Los mismos 50 m², pero con una semana entera parada en el medio
    r = calcular(monkeypatch, [(d, 10) for d in range(7, 12)], date(2026, 12, 19), 50, 50, date(2026, 12, 18))
    assert (r.m2_dia, r.termino, r.desfase) == (5, date(2027, 1, 1), 14)


def test_hoy_sin_reportes_no_baja_el_ritmo(monkeypatch):
    r = calcular(monkeypatch, [(d, 10) for d in range(7, 12)], date(2026, 12, 14), 50, 20)
    assert (r.m2_dia, r.termino) == (10, date(2026, 12, 15))


@pytest.mark.parametrize("dias, hecho, faltan", [([7, 8], 20, 50), ([], 0, 50), ([7, 8, 9], 30, 0)])
def test_sin_datos_o_terminada_no_inventa_fecha(monkeypatch, dias, hecho, faltan):
    assert calcular(monkeypatch, [(d, 10) for d in dias], date(2026, 12, 10), hecho, faltan).termino is None
