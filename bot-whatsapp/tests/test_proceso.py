"""El panel muestra lo que Katena hizo con cada mensaje, con los pasos que de verdad ocurrieron."""
from fastapi.testclient import TestClient

from app import main
from app.panel import acceso, proceso
from tests.test_avisos import JEFE, LUIS, PISO3, aviso, obra  # noqa: F401


def ultimo():
    return proceso.vivo(JEFE).sucesos[0]


def test_una_buena_una_mala_y_una_duda(obra):  # noqa: F811
    obra.mandar("Terminamos el 202 y el 204 va a la mitad", avances=[("202", 100), ("204", 50)], decide=("anotar", ""))
    s = ultimo()
    assert (s.tono, s.lotes, s.terminado) == ("buena", ["202", "204"], True) and [p.clave for p in s.pasos] == ["entendio", "reviso", "calculo", "foto", "aviso"]
    assert s.pasos[-1].titulo == "Le avisó a Juan por WhatsApp" and s.pasos[-1].detalle == "«Muy buena noticia»"
    assert s.pasos[3].detalle == "Del 202"
    assert s.pasos[0].detalle == "202 terminado. 204 al 50%" and "55 m²" in s.pasos[2].detalle and "$202.500" in s.pasos[2].detalle
    assert s.despues.trabado - s.antes.trabado == 202500 and s.despues.avance > s.antes.avance
    obra.mandar("Nos cerraron el piso 3 y el 204", aviso("cancha", departamentos=["204", *PISO3], hasta="2026-12-23"), decide=("anotar", ""))
    s = ultimo()
    assert s.tono == "mala" and s.plata < 0 and set(s.lotes) == {"204", *PISO3} and s.conviene and "recomienda" in [p.clave for p in s.pasos]
    obra.mandar("terminamos el de arriba", estado="revisar", decide=("preguntar", "¿Cuál, el 301 o el 302?"))
    s = ultimo()
    assert s.tono == "duda" and s.pasos[-2].detalle == "¿Cuál, el 301 o el 302?" and s.antes == s.despues
    n = len(proceso.vivo(JEFE).sucesos)
    obra.mandar("gracias jefe", estado="otro")  # conversar no es un suceso de la obra
    assert len(proceso.vivo(JEFE).sucesos) == n


def test_el_cobro_repetido_y_la_aprobacion_se_ven(obra):  # noqa: F811
    obra.mandar("Listo el 102", avances=[("102", 100)])
    assert ultimo().tono == "freno"
    obra.mandar("Terminamos el 202", avances=[("202", 100)])
    web = TestClient(main.app)
    web.cookies.set("panel", acceso.firmar(JEFE, "sesion"))
    assert web.post("/panel/api/obras/boldos/departamentos/202/respaldo", headers={"X-Panel": "1"}, json={"tipo": "acta", "referencia": "17"}).status_code == 200
    s = web.get("/panel/api/vivo").json()["sucesos"][0]
    assert s["titulo"] == "202 listo para cobrar" and s["despues"]["listo"] - s["antes"]["listo"] == 202500


def test_si_el_registro_falla_el_mensaje_sigue(obra, monkeypatch):  # noqa: F811
    monkeypatch.setattr(proceso, "paso", lambda *_: 1 / 0)
    assert "terminado" in obra.mandar("Terminamos el 202", avances=[("202", 100)])[LUIS]


def test_si_solo_se_pregunto_no_es_un_problema(obra):  # noqa: F811
    obra.mandar("nos cerraron un departamento", aviso("cancha", departamentos=["909"]))
    assert ultimo().tono == "duda" and ultimo().antes == ultimo().despues
    obra.mandar("Nos cerraron el piso 3 y el 202 y el 204", aviso("cancha", departamentos=["202", "204", *PISO3], sin_fecha=True))
    assert ultimo().tono == "mala" and "Falta saber hasta cuándo: con 1 día cuesta $" in next(p.detalle for p in ultimo().pasos if p.clave == "calculo")


def test_una_correccion_dice_lo_que_baja(obra):  # noqa: F811
    obra.mandar("Terminamos el 204", avances=[("204", 100)])
    obra.mandar("Me equivoqué, el 204 va a la mitad", avances=[("204", 50)], corrige=True)
    s = ultimo()
    calculo = next(p.detalle for p in s.pasos if p.clave == "calculo")
    assert s.titulo == "Corrección anotada" and "19 m² menos" in calculo and "La ganancia baja $" in calculo
