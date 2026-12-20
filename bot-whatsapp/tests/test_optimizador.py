"""Mover gente solo cuando el negocio completo gana."""
from datetime import date

from app.motor import Imprevisto, Obra, Persona
from app.optimizador import mejores, optimizar, vale_la_pena

LUNES = date(2026, 3, 2)


def obra(**k):
    return Obra(**{**dict(inicio=LUNES, termino=date(2026, 5, 29), hoy=LUNES, quedan={"101": 200.0}, hecho=0, ingreso=4_000_000,
                          personas=(Persona("a", 10, 4000, "m2"), Persona("b", 10, 4000, "m2")), feriados=False), **k})


PARADA = Imprevisto("x", "parada", LUNES, date(2026, 3, 6))
# Va tarde, con multa y gasto fijo cada día
TARDE = dict(termino=date(2026, 3, 13), multa_mil=10, gasto_dia=20_000, personas=(Persona("c", 10, 4000, "m2"),))


def test_lleva_a_los_parados_a_la_obra_que_va_tarde():
    m = optimizar({"parada": obra(imprevistos=(PARADA,)), "tarde": obra(**TARDE)})[0]
    assert (m.tipo, m.origen, m.obra, set(m.personas)) == ("mover", "parada", "tarde", {"a", "b"})
    assert (m.desde, m.hasta, m.dias) == (date(2026, 3, 3), date(2026, 3, 6), 4)  # justo lo que dura la detención
    assert m.despues["parada"].termino == m.antes["parada"].termino  # la de origen no pierde nada
    # 200 m² a 10 por día son 20 días. Con 20 m² más por 4 días: 80 menos, 8 días menos
    assert m.antes["tarde"].dias - m.despues["tarde"].dias == 8
    assert m.mejora == (m.antes["tarde"].atraso - m.despues["tarde"].atraso) * 40_000 + 8 * 20_000


def test_no_deja_tarde_a_una_obra_para_arreglar_otra():
    justa = obra(termino=date(2026, 3, 13))  # 200 m² a 20 por día: termina ese mismo viernes
    assert not [m for m in optimizar({"justa": justa, "tarde": obra(**TARDE)}) if m.origen == "justa"]


def test_no_lleva_gente_a_donde_no_se_puede_trabajar():
    cerrada = obra(**TARDE, imprevistos=(PARADA,))
    assert not [m for m in optimizar({"a": obra(), "cerrada": cerrada}) if m.tipo == "mover" and m.obra == "cerrada"]


def test_si_nada_conviene_no_recomienda():
    assert optimizar({"a": obra(), "b": obra()}) == []
    m = optimizar({"parada": obra(imprevistos=(PARADA,)), "tarde": obra(**TARDE)})[0]
    assert vale_la_pena(m, {"a": 1_000_000}) and not vale_la_pena(m, {"a": 100_000_000})


def test_pedir_plazo_ahorra_justo_la_multa_de_esos_dias():
    o = obra(termino=date(2026, 3, 13), multa_mil=10, imprevistos=(PARADA,))  # 5 días parada: termina el 20
    m = next(m for m in optimizar({"o": o}) if m.tipo == "plazo")
    assert (m.dias, m.mejora) == (7, 280_000)


def test_una_persona_no_se_recomienda_para_dos_lugares():
    tarde = {f"t{i}": obra(**{**TARDE, "personas": (Persona(f"c{i}", 10, 4000, "m2"),)}) for i in range(2)}
    top = mejores([m for m in optimizar({"parada": obra(imprevistos=(PARADA,)), **tarde}) if m.tipo == "mover"])
    gente = [p for m in top for p in m.personas]
    assert len(gente) == len(set(gente))


def test_no_atrasa_mas_una_obra_que_ya_va_tarde():
    atrasada = obra(termino=date(2026, 3, 6))  # termina el 13: una semana tarde, sin multa
    assert not [m for m in optimizar({"atrasada": atrasada, "tarde": obra(**TARDE)}) if m.origen == "atrasada"]
