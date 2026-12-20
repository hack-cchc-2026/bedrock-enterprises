"""Un aviso por WhatsApp mueve la estimación. Meta y Claude simulados; el resto es el sistema real."""
import hashlib
import hmac
import json
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, db, extractor, main, whatsapp
from app.panel import acciones, base, consultas, datos, imprevistos, modelos as m, sembrar

JEFE, LUIS, ROSA = "56911111111", "56922222222", "00000000008"
PISO3 = ["301", "302", "303", "304"]


@pytest.fixture
def obra(tmp_path, monkeypatch):
    for k, x in dict(DB_PATH=str(tmp_path / "t.db"), ARCHIVOS_DIR=str(tmp_path), WHATSAPP_APP_SECRET="test",
                     WHATSAPP_PHONE_NUMBER_ID="123", NUMEROS_PERMITIDOS=set(), TRANSCRIPCION="off").items():
        monkeypatch.setattr(config, k, x)
    monkeypatch.delenv("DEMO_EQUIPO", raising=False)
    monkeypatch.delenv("MODO_DEMO", raising=False)
    monkeypatch.setattr(base, "hoy", lambda: date(2026, 12, 21))  # lunes
    real = base.ahora  # los datos de ejemplo se fechan con el reloj: sin fijar el día, las pruebas cambian cada noche
    monkeypatch.setattr(base, "ahora", lambda: real().replace(year=2026, month=12, day=19))
    salidas, sistemas, sigue, botones_de, revisiones = [], [], {}, {}, []

    async def enviar(destino, texto, responder_a=None):
        salidas.append((destino, texto))
        return True

    async def opciones(destino, texto, botones=(), lista=(), boton=""):
        botones_de[destino] = [x[0] for x in (*botones, *lista)]
        salidas.append((destino, texto))
        return f"wamid-{len(salidas)}"

    async def nada(*_):
        pass

    async def crear(**k):
        if "Clasifica" in k["system"]:
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=json.dumps({"tipo": sigue["clase"]}))])
        if "registrar_boleta" in str(k.get("tools")):
            return SimpleNamespace(stop_reason="tool_use", content=[SimpleNamespace(type="tool_use", name="registrar_boleta", input=sigue["compra"])])
        if "output_config" in k:  # la revisión
            revisiones.append(k["messages"][0]["content"])
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=json.dumps(sigue["decision"]))] if sigue.get("decision") else [])
        sistemas.append(k["system"])
        return SimpleNamespace(content=[SimpleNamespace(type="tool_use", name="leer_reporte", input=sigue["lectura"])])

    monkeypatch.setattr(whatsapp, "enviar_texto", enviar)
    monkeypatch.setattr(whatsapp, "enviar_opciones", opciones)
    monkeypatch.setattr(whatsapp, "marcar_leido", nada)
    monkeypatch.setattr(extractor, "_cliente_claude", lambda: SimpleNamespace(messages=SimpleNamespace(create=crear)))
    with TestClient(main.app) as cliente:
        sembrar.sembrar(JEFE, LUIS)
        n = [0]

        def mandar(texto, *avisos, de=LUIS, avances=(), incidencia="", estado="claro", repetir=1, toca=None, cita=None, decide=None, corrige=False, clase="obra", compra=None, opciones=()):
            sigue.update({"clase": clase, "compra": compra})
            monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "prueba" if decide or compra else "")  # sin clave no hay revisión
            sigue["decision"] = decide and dict(decision=decide[0], pregunta=decide[1], anterior_sin_responder=decide[2:] == ("sigue",), por_que="",
                                                         opciones=[dict(texto=t, peor=p) for t, p in opciones])
            sigue["lectura"] = dict(estado=estado, incidencia=incidencia, corrige=corrige, imprevistos=list(avisos), avances=[
                dict(departamento=x, porcentaje_acumulado=p) for x, p in avances])
            n[0] += 1
            msg = {"id": f"m{n[0]}", "type": "text", "from": de, "text": {"body": texto}}
            if toca:
                msg |= {"type": "interactive", "interactive": {"type": "button_reply", "button_reply": {"id": toca, "title": texto}}}
            if cita:
                msg["context"] = {"id": cita}
            cuerpo = json.dumps({"entry": [{"changes": [{"value": {
                "messages": [msg], "metadata": {"phone_number_id": "123"}}}]}]}).encode()
            antes = len(salidas)
            for _ in range(repetir):
                firma = hmac.new(b"test", cuerpo, hashlib.sha256).hexdigest()
                assert cliente.post("/webhook", content=cuerpo, headers={"X-Hub-Signature-256": "sha256=" + firma}).status_code == 200
            return {d: t for d, t in salidas[antes:]}

        yield SimpleNamespace(mandar=mandar, sistemas=sistemas, revisiones=revisiones, botones=botones_de, salidas=salidas, ver=lambda: datos.obra(JEFE, "boldos").estimacion,
                              obra=lambda: datos.obra(JEFE, "boldos"))


def aviso(tipo, accion="nuevo", **k):
    return {"tipo": tipo, "accion": accion, **k}


def test_sin_cancha_mueve_el_edificio_avisa_y_se_anula(obra):
    antes = obra.ver()
    r = obra.mandar("No nos entregaron el piso 3, dicen que el miércoles",
                    aviso("cancha", departamentos=PISO3, hasta="2026-12-22", motivo="No entregaron el piso 3"),
                    incidencia="No entregaron el piso 3", repetir=2)
    assert "$" not in r[LUIS] and "Le avisé a tu jefe" in r[LUIS]
    assert "sin problema" in r[JEFE].lower() and "sigan en el 202 y el 204" in r[JEFE] and "Sin cancha: piso 3" in r[JEFE]
    o = obra.obra()
    assert [d.lote for d in o.departamentos if d.estado == "bloqueado"] == PISO3
    x = o.estimacion.imprevistos[0]
    assert len(o.estimacion.imprevistos) == len(antes.imprevistos) + 1 and x.quien == "Luis Soto"
    assert "miércoles 2026-12-23" in obra.sistemas[0] and "piso 3: 301, 302, 303, 304" in obra.sistemas[0]
    r = obra.mandar("anular", de=JEFE)
    assert "quité ese aviso" in r[JEFE] and obra.ver() == antes
    assert "quité ese aviso" not in obra.mandar("anular", de=JEFE)[JEFE]


def test_falta_material_pregunta_y_la_respuesta_cierra_el_ciclo(obra):
    antes = obra.ver()
    r = obra.mandar("Se acabó el adhesivo", aviso("material", motivo="Se acabó el adhesivo"), incidencia="Se acabó el adhesivo")
    assert "¿Pueden seguir trabajando" in r[LUIS] and obra.ver() == antes
    r = obra.mandar("No, estamos parados. Llega el miércoles",
                    aviso("material", detiene="si", hasta="2026-12-22", motivo="Se acabó el adhesivo"))
    assert "Katena le preguntó" in obra.sistemas[-1]
    assert "*Ojo con esto*" in r[JEFE] and "Te cuesta *$" in r[JEFE] and "% de lo que ganas" in r[JEFE] and "/panel/aviso/" in r[JEFE] and "$" not in r[LUIS]
    peor = obra.ver()
    assert peor.dinero.utilidad < antes.dinero.utilidad and peor.dias == antes.dias + 2
    r = obra.mandar("Ya llegó el adhesivo", aviso("material", "cerrar"))
    assert "*Buena noticia*" in r[JEFE] and obra.ver().termino == antes.termino
    obra.mandar("anular", de=JEFE)
    assert obra.ver().dias == peor.dias


def test_un_maestro_que_no_va(obra):
    antes = obra.ver()
    r = obra.mandar("Mañana no puedo ir, tengo médico", aviso("falta", persona="yo", desde="2026-12-22", motivo="Médico"))
    assert "No va Luis Soto, mañana" in r[JEFE]
    assert obra.ver().termino >= antes.termino
    r = obra.mandar("Al final sí puedo ir", aviso("falta", "cerrar", persona="yo"))
    assert "Vuelve Luis Soto" in r[JEFE] and obra.ver().imprevistos == antes.imprevistos
    r = obra.mandar("Rosa no sigue", aviso("renuncia", persona="Rosa"))
    assert "Rosa Muñoz ya no sigue" in r[JEFE] and obra.ver().dias > antes.dias


@pytest.mark.parametrize("texto, a, pregunta", [
    ("No entregaron el 301", aviso("cancha", departamentos=["302"]), "¿Cuáles son?"),       # la IA inventó otro
    ("No entregaron el 909", aviso("cancha", departamentos=["909"]), "no está en"),
    ("Pancho no viene", aviso("falta", persona="Pancho"), "No encuentro a «Pancho»"),
    ("Hay que rehacer el baño del 201", aviso("rehacer", departamentos=["201"]), "¿Cuántos m²"),
    ("No se puede trabajar", aviso("parada", desde="2026-12-24", hasta="2026-12-22"), "fechas"),
])
def test_con_dudas_pregunta_y_no_cambia_nada(obra, texto, a, pregunta):
    antes = obra.ver()
    assert pregunta in obra.mandar(texto, a)[LUIS]
    assert obra.ver() == antes


def test_el_mismo_aviso_con_mas_detalle_no_se_duplica(obra):
    n = len(obra.ver().imprevistos)
    obra.mandar("Cortaron el agua, estamos parados", aviso("parada", motivo="Cortaron el agua"))
    obra.mandar("Es hasta el miércoles", aviso("parada", hasta="2026-12-23"))
    x = obra.ver().imprevistos
    assert len(x) == n + 1 and x[0].hasta == date(2026, 12, 23) and x[0].motivo == "Cortaron el agua"
    obra.mandar("Seguimos parados", aviso("parada"))
    assert len(obra.ver().imprevistos) == n + 1


def test_avance_e_imprevisto_en_el_mismo_mensaje(obra):
    r = obra.mandar("Terminamos el 202 pero no hay luz, estamos parados", aviso("parada", motivo="No hay luz"),
                    avances=[("202", 100)], incidencia="No hay luz")
    assert "202: terminado" in r[LUIS] and "Obra detenida" in r[LUIS]
    assert "202 terminado" in r[JEFE] and "Obra detenida" in r[JEFE]


def test_si_el_jefe_resuelve_en_el_panel_deja_de_sumar(obra):
    obra.mandar("Se cortó la luz, parados", aviso("parada", motivo="Se cortó la luz"), incidencia="Se cortó la luz")
    acciones.resolver(JEFE, next(p.id for p in obra.obra().problemas if "luz" in p.texto), True)
    assert all(x.motivo != "Se cortó la luz" for x in obra.ver().imprevistos)
    obra.mandar("No entregaron el piso 3", aviso("cancha", departamentos=PISO3))
    acciones.bloquear(JEFE, "boldos", "301", m.BloquearEntrada(bloqueado=False, motivo=""))
    assert [d.lote for d in obra.obra().departamentos if d.estado == "bloqueado"] == PISO3[1:]


def test_la_foto_sin_numero_recuerda_cual_era(obra, tmp_path):
    (tmp_path / "f.jpg").write_bytes(b"x")
    obra.mandar("Terminamos el 202", avances=[("202", 100)])
    imprevistos.recordar(LUIS, "foto", None, {"mensaje": "foto1", "archivo": str(tmp_path / "f.jpg")})
    leidos = len(obra.sistemas)
    assert "guardé la foto del 202" in obra.mandar("es del 202")[LUIS]
    assert len(obra.sistemas) == leidos and datos.evidencias("boldos")["202"]
    assert imprevistos.pendiente(LUIS) is None


def test_el_jefe_simula_y_anota_desde_el_chat(obra):
    antes = obra.ver()
    vistas, dueno = consultas.contexto(JEFE)
    h = consultas.herramientas(JEFE, vistas, dueno)
    t = h["simular_imprevisto"][2](obra="boldos", tipo="falta", persona="Rosa", desde="2026-12-22", hasta="2026-12-24")
    assert "no se anotó nada" in t and obra.ver() == antes
    assert "*Grave*" in h["anotar_imprevisto"][2](obra="boldos", tipo="parada", desde="2026-12-22", hasta="2026-12-24")
    assert obra.ver().dias == antes.dias + 3
    obra.mandar("anular", de=JEFE)
    assert obra.ver() == antes
    assert "Falta un dato" in h["anotar_imprevisto"][2](obra="boldos", tipo="falta", persona="Pancho")
    assert "Falta saber" in h["anotar_imprevisto"][2](obra="ajena", tipo="parada")
    vistas, dueno = consultas.contexto(LUIS)
    assert "anotar_imprevisto" not in consultas.herramientas(LUIS, vistas, dueno)


def test_no_toca_otras_obras(obra):
    otras = [datos.obra(JEFE, c).estimacion for c in ("aromos", "central")]
    obra.mandar("No hay luz, parados", aviso("parada"))
    assert [datos.obra(JEFE, c).estimacion for c in ("aromos", "central")] == otras


# --- Un chat, separado por obra -------------------------------------------
def test_elige_obra_y_las_preguntas_son_de_esa(obra):
    r = obra.mandar("Obras", de=JEFE)
    assert "¿Qué obra" in r[JEFE] and obra.botones[JEFE] == ["obra:boldos", "obra:aromos", "obra:central", "obra:", "conviene"]
    r = obra.mandar("Los Aromos", de=JEFE, toca="obra:aromos")
    assert r[JEFE].startswith("🟧 *LOS AROMOS*") and "*Esta obra pierde plata*" in r[JEFE] and "&obra=aromos" in r[JEFE]
    r = obra.mandar("¿cuánto puedo cobrar?", de=JEFE)
    assert r[JEFE].startswith("🟧 *LOS AROMOS*") and "Boldos" not in r[JEFE]
    assert obra.mandar("¿cómo va Los Boldos?", de=JEFE)[JEFE].startswith("🟦 *LOS BOLDOS*")
    assert obra.mandar("¿cómo va?", de=JEFE)[JEFE].startswith("🟧 *LOS AROMOS*")  # nombrar otra no lo cambia
    r = obra.mandar("¿cuánto puedo cobrar en total?", de=JEFE)[JEFE]
    assert "en 3 obras" in r and not r.startswith("🟧")
    obra.mandar("todas", de=JEFE)
    assert "en 3 obras" in obra.mandar("¿cuánto puedo cobrar?", de=JEFE)[JEFE]


def test_un_aviso_de_otra_obra_llega_igual_y_se_anula_con_su_boton(obra):
    obra.mandar("los aromos", de=JEFE)
    antes = obra.ver()
    r = obra.mandar("Se cortó la luz, parados hasta el miércoles", aviso("parada", hasta="2026-12-23", motivo="Se cortó la luz"))
    assert r[JEFE].startswith("🟦 *LOS BOLDOS*\n🔴 *Grave*") and "obra:boldos" in obra.botones[JEFE]
    primero, cita = next(x for x in obra.botones[JEFE] if x.startswith("anular:")), f"wamid-{len(obra.salidas)}"
    # responder citando el aviso habla de Los Boldos, aunque esté en Los Aromos
    assert obra.mandar("¿cómo va?", de=JEFE, cita=cita)[JEFE].startswith("🟦")
    assert obra.mandar("¿cómo va?", de=JEFE)[JEFE].startswith("🟧")
    obra.mandar("No entregaron el piso 3", aviso("cancha", departamentos=PISO3))
    obra.mandar("Anular", de=JEFE, toca=primero)  # el primero, no el último
    assert [x.tipo for x in obra.ver().imprevistos][:1] == ["cancha"]
    obra.mandar("anular", de=JEFE)
    assert obra.ver() == antes
    assert "ya no se puede" in obra.mandar("Anular", de=JEFE, toca=primero)[JEFE]


def test_los_botones_revisan_permiso(obra):
    obra.mandar("No hay luz, parados", aviso("parada"))
    boton, antes = next(x for x in obra.botones[JEFE] if x.startswith("anular:")), obra.ver()
    for toca in (boton, "obra:boldos", "menu", "obra:'; DROP TABLE obras"):
        assert "$" not in obra.mandar("x", de=LUIS, toca=toca)[LUIS]
    assert obra.ver() == antes
    obra.mandar("x", de=JEFE, toca="obra:ajena")
    assert "¿Qué obra" in obra.salidas[-1][1]
    assert "¿Qué obra" not in obra.mandar("hola", estado="otro")[LUIS]  # el maestro no tiene menú


def test_sin_fecha_no_es_sin_problema(obra, monkeypatch):  # pasó en la prueba real, un sábado
    monkeypatch.setattr(base, "hoy", lambda: date(2026, 12, 19))
    zona = ["202", "204", *PISO3]
    r = obra.mandar("Nos cerraron el 202, el 204 y el piso 3, no tenemos dónde trabajar", aviso("cancha", departamentos=zona))
    assert "¿Hasta qué día" in r[LUIS] and "$" not in r[LUIS]
    assert "🟡 *Falta saber hasta cuándo*" in r[JEFE] and "Sin problema" not in r[JEFE] and "Con 5, *$" in r[JEFE] and "💡" not in r[JEFE]
    # «no sé»: no insiste ni le manda otro aviso al jefe
    r = obra.mandar("no sé", aviso("cancha", departamentos=zona, sin_fecha=True))
    assert JEFE not in r and "Avísame apenas sepas" in r[LUIS]
    r = obra.mandar("hasta el miércoles", aviso("cancha", departamentos=zona, hasta="2026-12-23"))
    assert "(antes no tenía fecha)" in r[JEFE] and "Te cuesta *$" in r[JEFE] and "💡" in r[JEFE] and "¿Hasta" not in r[LUIS]
    r = obra.mandar("al final es hasta el martes", aviso("cancha", departamentos=zona, hasta="2026-12-22"))
    assert "(antes, hasta el miércoles 23 de diciembre)" in r[JEFE] and "Ganas *$" in r[JEFE]


def test_sin_fecha_pero_pueden_seguir(obra):
    r = obra.mandar("El 301 está cerrado", aviso("cancha", departamentos=["301"]))
    assert "Por ahora no te cuesta plata" in r[JEFE]
    from app.panel import avisos
    a = avisos.leer(r[JEFE].rsplit("/", 1)[1])
    assert any(h.startswith("Que sigan en") for h in a.hacer) and "5 días" in a.numeros[-1].nombre


def test_la_ia_decide_si_pregunta_y_junta_la_respuesta(obra):
    antes = obra.ver().dinero.utilidad
    q = "¿El 202 también está cerrado, o pueden seguir ahí?"
    r = obra.mandar("Nos cerraron el piso 3, no hay dónde trabajar", aviso("cancha", departamentos=PISO3, hasta="2026-12-23"), decide=("preguntar", q))
    assert r[LUIS] == q and "«" + q in r[JEFE] and "no cambia todavía" in r[JEFE] and "También avisó" not in r[JEFE] and obra.ver().dinero.utilidad == antes
    visto = obra.revisiones[-1]  # lo que tuvo a la vista para decidir
    assert "no hay dónde trabajar" in visto and "Efecto:" in visto and "202" in visto and "$" not in visto
    r = obra.mandar("también", aviso("cancha", departamentos=["202", "204", *PISO3], hasta="2026-12-23"), decide=("anotar", ""))
    assert "no hay dónde trabajar" in obra.sistemas[-1] and "Te cuesta *$" in r[JEFE] and "202" not in r[LUIS].split("Sin cancha")[0]
    assert not imprevistos.pendiente(LUIS, "imprevisto")


def test_no_pregunta_para_siempre(obra):
    for _ in range(2):
        r = obra.mandar("el baño quedó más o menos", estado="revisar", decide=("preguntar", "¿De qué departamento hablas?"))
        assert r[LUIS].startswith("¿De qué")
    r = obra.mandar("ese po", estado="revisar", decide=("preguntar", "¿Cuál?"))
    assert "jefe" in r[LUIS] and "Habla con Luis" in r[JEFE] and not imprevistos.pendiente(LUIS, "imprevisto")


def test_la_revision_no_se_salta_al_codigo_ni_habla_de_plata(obra):
    r = obra.mandar("Terminamos el 905", avances=[("905", 100)], decide=("anotar", ""))
    assert "no está en" in r[LUIS]
    r = obra.mandar("Terminamos el 202", avances=[("202", 100)], decide=("preguntar", "¿Sabías que la multa es de $3.347?"))
    assert "$" not in r[LUIS] and "202: terminado" in r[LUIS]  # se descarta la pregunta y sigue el camino normal
    r = obra.mandar("Terminamos el 905", avances=[("905", 100)], decide=("preguntar", "¿Cuál terminaron, el 205 o el 303?"))
    assert "205" not in r[LUIS]  # la IA tampoco puede nombrar uno que no existe
    # Anota y pregunta a la vez; si la IA decide que no hace falta la fecha, no se pregunta
    r = obra.mandar("No hay cancha en el 301", aviso("cancha", departamentos=["301"]), decide=("anotar", ""))
    assert "¿" not in r[LUIS] and "Anotado" in r[LUIS]


def test_la_respuesta_puede_no_repetir_el_departamento(obra):
    obra.mandar("el 204 avanzó harto", avances=[("204", 80)], estado="revisar", decide=("preguntar", "¿Cuánto llevan del 204, más o menos?"))
    r = obra.mandar("como la mitad", avances=[("204", 50)], decide=("anotar", ""))
    assert "204: 50% hecho" in r[LUIS]


def test_la_peor_opcion_va_destacada_y_se_responde_con_el_numero(obra):
    r = obra.mandar("nos cerraron una parte del piso 3", aviso("cancha", departamentos=["301"], hasta="2026-12-23"),
                    decide=("preguntar", "¿Qué está cerrado en el piso 3?"), opciones=[("Solo el 301", False), ("Todo el piso 3", True)])
    assert r[LUIS] == "¿Qué está cerrado en el piso 3?\n\n1. Solo el 301\n🔴 *2. Todo el piso 3 (lo más grave)*\n\nResponde con el número."
    r = obra.mandar("2", aviso("cancha", departamentos=PISO3, hasta="2026-12-23"), decide=("anotar", ""))
    assert "Mensaje de Luis Soto: «Todo el piso 3»" in obra.revisiones[-1] and "1. Solo el 301. 2. Todo el piso 3." in obra.sistemas[-1]
    assert [d.lote for d in obra.obra().departamentos if d.estado == "bloqueado"] == PISO3 and "piso 3" in r[JEFE]
    assert not imprevistos.pendiente(LUIS, "imprevisto")


def test_las_opciones_pasan_los_mismos_filtros(obra):
    def preguntar(opciones):
        return obra.mandar("el baño quedó más o menos", estado="revisar", decide=("preguntar", "¿Cuál es?"), opciones=opciones)[LUIS]
    assert "$" not in preguntar([("El 301", False), ("El 302, son $200.000", True)])  # sin plata
    assert "909" not in preguntar([("El 301", False), ("El 909", True)])  # ni departamentos inventados
    assert "🔴" not in preguntar([("El 301", True), ("El 302", True)])  # si dan lo mismo, no se destaca ninguna


def test_la_pregunta_fija_tambien_destaca_la_peor(obra):
    r = obra.mandar("Falta pegamento", aviso("material", motivo="Falta pegamento"))
    assert "1. Podemos seguir en otra cosa" in r[LUIS] and "🔴 *2. Estamos parados (lo más grave)*" in r[LUIS] and "$" not in r[LUIS]


def test_pide_la_foto_de_lo_que_se_termino_y_no_otra(obra, tmp_path):
    foto = tmp_path / "f.jpg"
    foto.write_bytes(b"x")
    def mandar_foto(n, texto=""):
        return acciones.guardar_evidencia(LUIS, f"foto{n}", str(foto), texto)
    r = obra.mandar("Terminamos el 204", avances=[("204", 100)])[LUIS]
    assert r.endswith("📷 *Mándame una foto del 204*\nEn el comentario escribe solo: 204") and "foto del 202" not in r
    # Dice otro departamento, que ni está terminado: se pregunta y no se guarda
    r = mandar_foto(1, "301")
    assert "Te pedí la foto del 204" in r and "dice 301" in r and not {"204", "301"} & set(datos.evidencias("boldos"))
    # Sin número: es la que se le pidió
    assert "guardé la foto del 204" in mandar_foto(2) and list(datos.evidencias("boldos")["204"])
    assert "¿De qué departamento es" in mandar_foto(3)  # ya no hay ninguna pedida: no se adivina
    # Si lo vuelve a decir, se le dice que ya hay una y se puede mandar otra
    r = obra.mandar("Terminamos el 204", avances=[("204", 100)])[LUIS]
    assert "Del 204 ya tengo una foto" in r and "mándame otra del 204" in r


def test_dos_fotos_pedidas_no_se_adivina_cual_es(obra, tmp_path):
    foto = tmp_path / "f.jpg"
    foto.write_bytes(b"x")
    r = obra.mandar("Terminamos el 202 y el 204", avances=[("202", 100), ("204", 100)])[LUIS]
    assert "una foto del 202 y otra del 204" in r
    assert "del 202 o del 204" in acciones.guardar_evidencia(LUIS, "f1", str(foto), "")
    assert "Todavía me falta la del 204" in acciones.guardar_evidencia(LUIS, "f2", str(foto), "202")
    assert "guardé la foto del 204" in acciones.guardar_evidencia(LUIS, "f3", str(foto), "")


def test_si_queda_a_medias_o_ya_esta_aprobado_no_pide_foto(obra):
    assert "📷" not in obra.mandar("El 202 va a la mitad", avances=[("202", 50)])[LUIS]
    assert "📷" not in obra.mandar("No hay cancha en el 301", aviso("cancha", departamentos=["301"], hasta="2026-12-23"))[LUIS]
