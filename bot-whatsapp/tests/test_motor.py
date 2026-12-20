"""Cuentas hechas a mano. Obra de 400 m² a $10.000, dos maestros de 5 m² y $30.000 por día."""
from datetime import date

import pytest

from app.motor import Imprevisto, Obra, Persona, estimar, feriados, plan, se_trabaja

LUNES = date(2026, 3, 2)
A, B = Persona("a", 5, 30000), Persona("b", 5, 30000)


def obra(**cambios):
    return Obra(**{**dict(inicio=LUNES, termino=date(2026, 4, 30), hoy=LUNES, quedan={"101": 200.0, "201": 200.0}, hecho=0,
                          ingreso=4_000_000, personas=(A, B), feriados=False), **cambios})


def imprevisto(tipo, desde=LUNES, **k):
    return Imprevisto("x", tipo, desde, **k)


def test_sin_imprevistos():
    e = estimar(obra())
    assert (e.ahora.dias, e.ahora.mano_obra, e.ahora.utilidad) == (40, 2_400_000, 1_600_000)
    assert e.dia_parado == 60000


@pytest.mark.parametrize("x, dias, plata", [
    (imprevisto("parada", hasta=date(2026, 3, 5)), 4, -240_000),                        # cuatro días, se pagan igual
    (imprevisto("cancha", hasta=date(2026, 3, 5), lotes=frozenset({"201"})), 0, 0),     # siguen en el 101
    (imprevisto("cancha", hasta=date(2026, 3, 5), lotes=frozenset({"101", "201"})), 4, -240_000),
    (imprevisto("falta", hasta=date(2026, 3, 5), persona="b"), 2, 0),                   # faltan 20 m²; no se le paga
    (imprevisto("renuncia", persona="b"), 40, 0),
    (imprevisto("rehacer", hasta=LUNES, m2=20), 2, -120_000),
    (imprevisto("refuerzo", m2=10, costo=80000), -20, -400_000),
])
def test_cada_imprevisto(x, dias, plata):
    assert estimar(obra(imprevistos=(x,))).impactos["x"] == (dias, plata)


def test_la_multa_y_los_costos_entran_en_la_ganancia():
    e = estimar(obra(termino=date(2026, 4, 14), multa_mil=2, gasto_dia=1000, material_m2=500, gastado=50_000))
    # 40 días hábiles desde el 2 de marzo terminan el 24 de abril: 10 días corridos tarde
    assert (e.ahora.termino, e.ahora.multa) == (date(2026, 4, 24), 80_000)
    assert e.ahora.utilidad == 4_000_000 - 2_400_000 - 80_000 - 40_000 - 200_000 - 50_000


def test_a_trato_el_atraso_no_sube_el_pago_por_m2():
    a = Persona("a", 10, 5000, "m2")
    e = estimar(obra(personas=(a,), imprevistos=(imprevisto("parada", hasta=date(2026, 3, 5)),)))
    assert e.ahora.mano_obra == 2_000_000 and e.impactos["x"] == (4, 0)


def test_lo_medido_corrige_lo_esperado_sin_contar_dos_veces_el_dia_perdido():
    # 10 días hábiles, 2 parados por material. En los otros 8 hicieron 40 m², la mitad de lo esperado
    o = obra(hoy=date(2026, 3, 16), hecho=40, quedan={"101": 160.0, "201": 200.0},
             imprevistos=(imprevisto("material", hasta=date(2026, 3, 3)),))
    e = estimar(o)
    assert e.factor == pytest.approx((5 + 10 * .5) / 15)
    assert estimar(obra(hoy=date(2026, 3, 16), hecho=40, quedan=o.quedan)).factor < e.factor


def test_abierto_cuenta_hasta_hoy_y_no_termina_si_no_queda_nadie():
    assert estimar(obra(imprevistos=(imprevisto("parada"),))).impactos["x"][0] == 1
    assert estimar(obra(personas=(A,), imprevistos=(imprevisto("renuncia", persona="a"),))).ahora is None


def test_el_plan_usa_el_contrato_original():
    o = obra(hoy=date(2026, 3, 16), hecho=10, quedan={"101": 190.0, "201": 200.0}, ingreso=5_000_000)
    assert plan(o, {"101": 200.0, "201": 200.0}, 4_000_000, date(2026, 4, 30), 0).utilidad == 1_600_000


def test_calendario_de_chile():
    # Los 17 feriados nacionales de 2027, incluido el viernes 17 de septiembre
    assert sorted(feriados(2027)) == [date(2027, *x) for x in (
        (1, 1), (3, 26), (3, 27), (5, 1), (5, 21), (6, 21), (6, 28), (7, 16), (8, 15), (9, 17), (9, 18), (9, 19),
        (10, 11), (10, 31), (11, 1), (12, 8), (12, 25))]
    o = obra(feriados=True)
    assert not se_trabaja(o, date(2026, 12, 25)) and not se_trabaja(o, date(2026, 12, 26))
    assert se_trabaja(obra(sabado=True), date(2026, 12, 26)) and not se_trabaja(obra(sabado=True), date(2026, 12, 27))
