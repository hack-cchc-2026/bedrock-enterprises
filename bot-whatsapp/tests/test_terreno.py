"""Demo ejecutable sin tráfico externo. Se simulan la API de Meta y la lectura de Claude."""
import asyncio
import hashlib
import hmac
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import config, db, extractor, main, obras, terreno, whatsapp

MAESTRO = "00000000002"
JEFE = "00000000001"
PARTE = "Obra Los Boldos, terminamos el 202 y dejamos el 204 a la mitad. Falta adhesivo."


def lectura(*pares, incidencia=""):
    return dict(estado="claro", incidencia=incidencia, avances=[
        dict(departamento=d, porcentaje_acumulado=p) for d, p in pares
    ])


@pytest.fixture
def piloto(tmp_path, monkeypatch):
    for clave, valor in dict(DB_PATH=str(tmp_path / "piloto.db"), ARCHIVOS_DIR=str(tmp_path),
                             WHATSAPP_APP_SECRET="test", WHATSAPP_PHONE_NUMBER_ID="123",
                             NUMEROS_PERMITIDOS=set(), TRANSCRIPCION="off").items():
        monkeypatch.setattr(config, clave, valor)
    plan = obras.Plan.model_validate_json(
        (Path(__file__).parents[1] / "ejemplos/boldos.json").read_bytes()
    )
    salidas, llamadas = [], []

    async def enviar(destino, texto):
        salidas.append((destino, texto))

    async def leido(msg_id):
        pass

    async def crear(**kwargs):
        llamadas.append(kwargs)
        assert kwargs["tools"][0]["name"] == "leer_reporte"
        bloque = SimpleNamespace(type="tool_use", name="leer_reporte", input=datos)
        return SimpleNamespace(content=[bloque])

    monkeypatch.setattr(whatsapp, "marcar_leido", leido)
    monkeypatch.setattr(whatsapp, "enviar_texto", enviar)
    monkeypatch.setattr(extractor, "_cliente_claude",
                        lambda: SimpleNamespace(messages=SimpleNamespace(create=crear)))
    with TestClient(main.app) as cliente:
        obras.importar(plan)

        def mandar(msg_id, texto, resultado=None, remitente=MAESTRO, receptor="123"):
            nonlocal datos
            datos = resultado
            msg = {"id": msg_id, "type": "text", "from": remitente, "text": {"body": texto}}
            valor = {"messages": [msg], "metadata": {"phone_number_id": receptor}}
            body = json.dumps({"entry": [{"changes": [{"value": valor}]}]}).encode()
            firma = hmac.new(b"test", body, hashlib.sha256).hexdigest()
            r = cliente.post("/webhook", content=body, headers={"X-Hub-Signature-256": "sha256=" + firma})
            assert r.status_code == 200

        datos = None
        yield SimpleNamespace(plan=plan, mandar=mandar, salidas=salidas, llamadas=llamadas,
                              resumen=lambda: obras.resumen(plan))


def test_corte_boldos(piloto):
    p = piloto
    base = p.resumen()
    assert (base["instalado_m2"], base["anterior_m2"], base["presentable_m2"]) == (223.52, 148.76, 74.76)
    assert base["neto_estimado"] == 420525
    reporte = lectura(("202", 100), ("204", 50), incidencia="Falta adhesivo")
    p.mandar("uno", PARTE, reporte)
    p.mandar("uno", PARTE, reporte)
    assert len(p.llamadas) == 1
    assert [d for d, _ in p.salidas] == [MAESTRO, JEFE]
    confirmacion, aviso = p.salidas[0][1], p.salidas[1][1]
    assert all(s in confirmacion for s in ["202: terminado", "204: 50%", "Falta adhesivo", "foto del 202", "corrijo"])
    assert "$" not in confirmacion
    assert all(s in aviso for s in ["Falta adhesivo", "19 m²", "respaldo", "$420.525"])
    print(aviso)
    assert p.resumen()["instalado_m2"] == 278.52
    assert p.resumen()["bitacora"][0]["original"] == PARTE

    p.mandar("dos", PARTE, reporte)
    assert [r["incremento_m2"] for r in p.resumen()["bitacora"]] == [0, 55]
    p.mandar("tres", "Listo el 102", lectura(("102", 100)))
    assert "corte anterior" in p.salidas[-1][1]
    assert p.resumen()["instalado_m2"] == 278.52
    for comando in ["validar boldos 202 acta-17", "obra boldos"]:
        p.mandar(comando, comando)
        assert "$" not in p.salidas[-1][1]
    assert p.resumen()["neto_estimado"] == 420525
    for i, depto in enumerate(["202", "204", "202"]):
        p.mandar(f"revisar-{i}", f"validar boldos {depto} acta-{i}", remitente=JEFE)
        assert p.resumen()["neto_estimado"] == 623025
        if i == 0:
            print(p.salidas[-1][1])
        else:
            assert "Sin cambios" in p.salidas[-1][1]
    p.mandar("cuatro", "Terminamos el 204", lectura(("204", 100)))
    p.mandar("cinco", "validar boldos 204 acta-2", remitente=JEFE)
    db.iniciar()
    final = p.resumen()
    assert final["presentable_m2"] == 148.76
    assert (final["bruto"], final["devolucion"], final["retencion"]) == (1115700, 223140, 55785)
    assert final["neto_estimado"] == 836775
    p.mandar("seis", "obra", remitente=JEFE)
    print(p.salidas[-1][1])
    assert "$836.775" in p.salidas[-1][1]


@pytest.mark.parametrize("texto,resultado", [
    ("202 y 909 listos", lectura(("202", 100), ("909", 100))),
    ("202 y 201", lectura(("202", 100), ("201", 50))),
    ("Listo el 202", lectura(("202", 101))),
    ("Listo el 202", lectura(("204", 100))),
    ("Listo el 202", lectura(("202", 100), ("202", 80))),
    ("Listo el baño", dict(estado="revisar", avances=[], incidencia="")),
    ("Listo el 202", None),
])
def test_revision_atomica(piloto, texto, resultado):
    piloto.mandar("a", texto, resultado)
    assert piloto.resumen()["instalado_m2"] == 223.52
    assert piloto.resumen()["bitacora"][0]["motivo"]
    (maestro, pregunta), (jefe, aviso) = piloto.salidas
    assert (maestro, jefe) == (MAESTRO, JEFE)
    assert "Anotado" not in pregunta and "$" not in pregunta
    assert "Sin cambios" in aviso and texto not in aviso


def test_aislamiento_y_recuperacion(piloto):
    otro = piloto.plan.model_copy(update={"codigo": "norte", "responsable": "00000000003"})
    obras.importar(otro)
    piloto.mandar("a", "Terminamos el 202", lectura(("202", 100)))
    assert not piloto.llamadas and piloto.salidas[0][0] == MAESTRO
    assert not piloto.resumen()["bitacora"]
    with pytest.raises(ValueError):
        obras.pendiente("a", "desconocida")
    assert asyncio.run(terreno.procesar("a", "boldos", notificar=False))
    assert piloto.resumen()["instalado_m2"] == 259.52
    assert not obras.resumen(otro)["bitacora"]
    piloto.mandar("muro", "Terminamos el muro norte del 202", lectura(("202", 100)))
    assert obras.pendiente("muro")[2] is None
    piloto.mandar("b", "Norte, terminé 204", lectura(("204", 100)))
    assert piloto.salidas[-1][0] == otro.responsable
    assert obras.resumen(otro)["instalado_m2"] == 261.52


def test_receptor_y_lista_de_acceso(piloto, monkeypatch):
    monkeypatch.setattr(config, "NUMEROS_PERMITIDOS", {MAESTRO})
    piloto.mandar("a", PARTE, lectura(("202", 100)), receptor="otro")
    assert not piloto.resumen()["bitacora"]
    piloto.mandar("b", PARTE, lectura(("202", 100)))
    assert piloto.resumen()["instalado_m2"] == 259.52
    assert [d for d, _ in piloto.salidas] == [MAESTRO]


def test_recuperar_tras_reinicio(piloto, monkeypatch):
    async def sin_proceso(*args):
        pass
    monkeypatch.setattr(main, "procesar_mensaje", sin_proceso)
    piloto.mandar("a", PARTE, lectura(("202", 100)))
    db.iniciar()
    assert obras.pendiente("a")[1] == PARTE
    assert asyncio.run(terreno.procesar("a", "boldos", notificar=False))
    assert not asyncio.run(terreno.procesar("a", "boldos", notificar=False))
    assert piloto.resumen()["instalado_m2"] == 259.52


def test_maestro_corrige_solo_lo_suyo(piloto):
    piloto.mandar("a", "Terminamos el 202", lectura(("202", 100)))
    piloto.mandar("b", "El 202 va en 80%", lectura(("202", 80)))
    assert piloto.resumen()["instalado_m2"] == 259.52 and "corrijo" in piloto.salidas[-2][1]
    piloto.mandar("c", "Corrijo: el 202 va en 80%", lectura(("202", 80)))
    assert piloto.resumen()["instalado_m2"] == 252.32
    piloto.mandar("d", "Corrijo: el 201 va en 80%", lectura(("201", 80)))  # ya revisado
    assert piloto.resumen()["instalado_m2"] == 252.32


def test_consulta_no_es_reporte(piloto):
    piloto.mandar("a", "¿Cómo va el 204?")
    assert not piloto.llamadas and not piloto.resumen()["bitacora"]


def test_push_por_cambio(piloto, monkeypatch):
    import base64
    import os

    import http_ece
    import requests
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    from app.panel import acceso, push

    def codificar(datos):
        return base64.urlsafe_b64encode(datos).decode().rstrip("=")

    privada = ec.generate_private_key(ec.SECP256R1())
    auth = os.urandom(16)
    publica = privada.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    destino = {"endpoint": "https://fcm.googleapis.com/fcm/send/prueba"}
    sub = dict(destino, keys={"auth": codificar(auth), "p256dh": codificar(publica)})
    recibidos = []
    intentos = []

    def proveedor(self, metodo, url, **opciones):
        intentos.append(url)
        assert url == destino["endpoint"] and not opciones["allow_redirects"]
        assert opciones["headers"]["Authorization"].startswith("vapid ")
        carga = http_ece.decrypt(opciones["data"], private_key=privada, auth_secret=auth, version="aes128gcm")
        recibidos.append(json.loads(carga))
        respuesta = requests.Response()
        respuesta.status_code = 410 if len(recibidos) == 4 else 201
        respuesta._content = b""
        return respuesta

    monkeypatch.setattr(requests.Session, "request", proveedor)
    cliente = TestClient(main.app)
    ruta = "/panel/api/push/"
    cliente.headers["X-Panel"] = "1"
    assert cliente.post(ruta + "activar", json=sub).status_code == 401
    cliente.cookies.set("panel", acceso.firmar(JEFE, "sesion"))
    clave = cliente.get(ruta + "clave").json()["clave"]
    assert len(clave) == 87 and clave == push.publica()
    assert cliente.post(ruta + "activar", json=dict(sub, endpoint="https://otro.example/send")).status_code == 422
    assert cliente.post(ruta + "activar", json=sub).is_success
    assert cliente.post(ruta + "estado", json=destino).json()["activo"]
    assert cliente.post(ruta + "desactivar", json=destino).is_success
    assert not push.activo(JEFE, destino["endpoint"])
    assert cliente.post(ruta + "activar", json=sub).is_success
    push.guardar("999999999", push.Suscripcion(**dict(sub, endpoint=destino["endpoint"] + "otro")))
    piloto.mandar("consulta", "obra", remitente=JEFE)
    for _ in range(2):
        piloto.mandar("uno", PARTE, lectura(("202", 100), incidencia="Falta adhesivo"))
    piloto.mandar("igual", "Listo el 202", lectura(("202", 100)))
    assert recibidos == [{"titulo": "Nueva incidencia", "ruta": "/panel/obras/boldos"}]
    from app.panel import acciones
    acciones.guardar_evidencia(MAESTRO, "foto", "foto.jpg", "202 y 204")
    push.notificar("foto")
    assert recibidos[1:] == [{"titulo": "Foto por revisar", "ruta": "/panel/obras/boldos"}]
    db.guardar_boleta("gasto", MAESTRO, "Luis", "", {"es_documento_valido": True})
    push.notificar("gasto")
    assert recibidos[2:] == [{"titulo": "Nuevo gasto", "ruta": "/panel/gastos"}]
    piloto.mandar("otro", "Listo el 204", lectura(("204", 100)))
    assert intentos == [destino["endpoint"]] * 4
    assert recibidos[-1]["titulo"] == "Avance actualizado"
    assert not push.activo(JEFE, destino["endpoint"])
