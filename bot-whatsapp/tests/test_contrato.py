"""El contrato vigente y el cobro tienen que decir siempre lo mismo."""
import pytest
from fastapi import HTTPException

from app import config, db
from app.panel import acciones, base, consultas, contrato, datos, modelos as m, sembrar

JEFE = sembrar.JUAN


@pytest.fixture(autouse=True)
def demo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("DEMO_EQUIPO", raising=False)
    db.iniciar()
    base.iniciar()
    sembrar.sembrar()


def cambio(campo, valor):
    return contrato.cambiar(JEFE, "boldos", m.CambioEntrada(campo=campo, valor=valor, motivo="Se acordó en obra"))


def test_la_version_vigente_calza_con_los_calculos():
    for codigo in sembrar.FICHAS:
        v = datos.mi_obra(JEFE, codigo)
        hoy = {c.campo: c.dato for c in contrato.contrato(v).versiones[-1].condiciones}
        assert hoy["precio_m2"] == str(v.plan.precio_m2) and hoy["termino"] == v.termino.isoformat()
        assert hoy["retencion_pct"] == str(v.plan.retencion_pct)
    o = datos.obra(JEFE, "boldos")
    assert (o.contrato.versiones[-1].total, o.cobro.neto, len(o.contrato.versiones)) == (3347100, 420525, 3)
    assert o.etapas[0].detalle == "2 cambios"


def test_cambiar_el_precio_mueve_el_cobro_abierto_y_no_los_anteriores():
    cobrado = datos.cobros(JEFE).anteriores
    cambio("precio_m2", "$8.000")
    o = datos.obra(JEFE, "boldos")
    assert o.cobro.precio_m2 == 8000 and o.cobro.neto == 448560
    assert [c.antes for c in o.contrato.versiones[-1].condiciones if c.antes] == ["$7.500"]
    assert datos.cobros(JEFE).anteriores == cobrado
    contrato.deshacer(JEFE, "boldos", 4)
    assert datos.obra(JEFE, "boldos").cobro.neto == 420525


def test_no_cambia_la_plata_con_el_cobro_preparado():
    acciones.aprobar(JEFE, "boldos", 420525)
    with pytest.raises(HTTPException) as e:
        cambio("retencion_pct", "10")
    assert e.value.status_code == 409
    cambio("multa", "No tiene")


@pytest.mark.parametrize("campo, valor", [("devolucion_pct", "96"), ("precio_m2", "0"), ("precio_m2", "7,5"), ("retencion_pct", "5.5"),
                                          ("termino", "2020-01-01"), ("precio_m2", "7500")])
def test_rechaza_valores_malos(campo, valor):
    with pytest.raises(HTTPException):
        cambio(campo, valor)
    assert len(datos.obra(JEFE, "boldos").contrato.versiones) == 3


def test_los_maestros_no_ven_el_contrato():
    with pytest.raises(HTTPException):
        contrato.cambiar(sembrar.LUIS, "boldos", m.CambioEntrada(campo="multa", valor="x", motivo="prueba"))
    vistas, dueno = consultas.contexto(sembrar.LUIS)
    assert not dueno and "contrato" not in consultas.herramientas(sembrar.LUIS, vistas, dueno)


def test_una_base_antigua_recibe_el_contrato_una_sola_vez():
    with db.conexion() as con:
        con.execute("DELETE FROM contratos")
    assert len(datos.obra(JEFE, "boldos").contrato.versiones) == 1  # sin guardar, muestra lo importado
    contrato.sembrar_demo()
    cambio("pago", "A 15 días")
    contrato.sembrar_demo()
    assert len(datos.obra(JEFE, "boldos").contrato.versiones) == 4
