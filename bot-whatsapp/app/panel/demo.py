"""Demo sin Meta (MODO_DEMO=1). Los mensajes simulados recorren el mismo camino que los reales."""
import json
from datetime import timedelta
import logging
import mimetypes
import os
import re
import secrets
from contextvars import ContextVar
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from .. import config, db, extractor, obras, terreno, transcriptor
from . import acceso, base, consultas, registrar_entrada, sembrar
from . import modelos as m

log = logging.getLogger("panel")

QUIEN = {"juan": "00000000001", "luis": "00000000002"}
_simulado: ContextVar[bool] = ContextVar("simulado", default=False)
guion: ContextVar[dict] = ContextVar("guion", default={})  # lo que trae escrito cada paso de simular.py
_claude_fallo = False


def simulando() -> bool:
    """True mientras corre un paso de la simulación: ahí los personajes ficticios hablan entre ellos."""
    return _simulado.get()


def activa() -> bool:
    return os.getenv("MODO_DEMO") == "1"


def iniciar():
    if not activa():
        return
    if not config.WHATSAPP_APP_SECRET:
        config.WHATSAPP_APP_SECRET = secrets.token_hex(32)  # sin él, terreno ignora los reportes
    if config.NUMEROS_PERMITIDOS:
        config.NUMEROS_PERMITIDOS = config.NUMEROS_PERMITIDOS | set(sembrar.PERSONAS)
    if not getattr(terreno.interpretar, "de_demo", False):
        terreno.interpretar = _con_respaldo(terreno.interpretar)
        transcriptor.transcribir = _con_dictado(transcriptor.transcribir)
        extractor.analizar_boleta = _con_boleta(extractor.analizar_boleta)
    # En la nube no hay consola: los teléfonos reales de la demo van en estas dos variables
    jefe, maestro = (re.sub(r"\D", "", os.getenv(x, "")) or None for x in ("DEMO_JEFE", "DEMO_MAESTRO"))
    previo = json.loads(base.ajuste("demo") or "null")
    if not previo or (jefe and jefe != previo["jefe"]) or (maestro and maestro != previo["maestro"]):
        sembrar.sembrar(jefe, maestro)
    else:
        sembrar.contrato.sembrar_demo()  # bases de antes de que existiera el contrato
        sembrar.sumar_equipo()
    print(f"\n  Panel de la demo (el enlace dura 30 minutos):\n  "
          f"{acceso.enlace(QUIEN['juan'], config.PANEL_URL or 'http://localhost:' + os.getenv('PORT', '8000'))}\n",
          flush=True)


# --- Lectura sin Claude ---------------------------------------------------
def _con_respaldo(original):
    """Si Claude no está, los mensajes simulados se leen con reglas. Los reales nunca."""
    async def interpretar(texto, plan, contexto=""):
        global _claude_fallo
        if not _simulado.get():
            return await original(texto, plan, contexto)
        if consultas.con_clave():
            try:
                lectura = await original(texto, plan, contexto)
                _claude_fallo = False
                return lectura
            except Exception as e:
                _claude_fallo = True
                log.warning("Claude no pudo leer el mensaje de la demo (%s): se usan reglas", type(e).__name__)
        if "lectura" in guion.get():
            return obras.Lectura.model_validate(guion.get()["lectura"])
        return leer_con_reglas(texto, plan)
    interpretar.de_demo = True
    return interpretar


def _con_dictado(original):
    """Los audios del guion traen su texto: no hay una grabación que transcribir."""
    async def transcribir(contenido, mime):
        return guion.get()["dictado"] if "dictado" in guion.get() else await original(contenido, mime)
    return transcribir


def _con_boleta(original):
    """Las boletas del guion las lee Claude. Sin Claude, se usan los datos con que se dibujó la imagen."""
    async def analizar_boleta(contenido, mime, texto_extra=None):
        if "boleta" not in guion.get():
            return await original(contenido, mime, texto_extra)
        if consultas.con_clave():
            try:
                leida = await original(contenido, mime, texto_extra)
                if leida.get("es_documento_valido") and leida.get("legible"):
                    return leida
            except Exception as e:
                log.warning("Claude no pudo leer la boleta del guion (%s)", type(e).__name__)
        return dict(guion.get()["boleta"])
    return analizar_boleta


def _imprevisto_con_reglas(t: str, plan) -> obras.Lectura | None:
    lotes = re.findall(r"(?<!\d)\d{3,4}(?!\d)", t)
    if piso := re.search(r"piso (\d)", t):
        lotes = [x for x in plan.superficies if x[:-2] == piso[1]]
    llego = re.search(r"\b(ya|por fin)\b", t) and not re.search(r"\bno\b", t)
    if re.search(r"cancha|entreg", t) and lotes:
        tipo = {"tipo": "cancha", "departamentos": sorted(lotes)}
    elif re.search(r"no (puedo|voy a) (ir|poder)|no voy", t):
        tipo = {"tipo": "falta", "persona": "yo"}
        if "manana" in t:
            tipo["desde"] = (base.hoy() + timedelta(1)).isoformat()
    elif re.search(r"parad|no se puede trabajar|cortaron", t) or (llego and re.search(r"llego|volvio", t)):
        tipo = {"tipo": "material" if re.search(r"adhesivo|material|ceramica|fragu", t) else "parada", "detiene": "si"}
    else:
        return None
    nuevo = not llego
    return obras.Lectura(estado="claro", avances=[], incidencia="", imprevistos=[
        obras.Aviso(accion="nuevo" if nuevo else "cerrar", **tipo)])


def leer_con_reglas(texto: str, plan=None) -> obras.Lectura:
    # ponytail: solo entiende frases como las de la demo; para lo demás está Claude
    t = consultas.limpio(texto)
    if "?" in texto or re.match(r"\s*(como|cuanto|que|quien|cuando) ", t):
        return obras.Lectura(estado="otro", avances=[], incidencia="")
    if plan and not re.search(r"termin|mitad|%", t) and (imprevisto := _imprevisto_con_reglas(t, plan)):
        return imprevisto
    falta = re.search(r"\b(falta\w*|no hay|no queda\w*|se acabo)\b[^.;\n]*", t)
    incidencia = texto[falta.start():falta.end()].strip() if falta and len(t) == len(texto) else ""
    if falta and not incidencia:  # limpio() cambió el largo: se busca en el original
        incidencia = re.search(r"(?i)(falta\w*|no hay|no queda\w*|se acab\w*)[^.;\n]*", texto)[0].strip()
    cuerpo = t[:falta.start()] if falta else t
    avances, desde = [], 0
    numeros = list(re.finditer(r"(?<![\w%])\d{3,4}(?![\w%])", cuerpo))
    for i, n in enumerate(numeros):
        antes = cuerpo[desde:n.start()]
        despues = cuerpo[n.end():numeros[i + 1].start() if i + 1 < len(numeros) else len(cuerpo)]
        pct = re.search(r"(\d{1,3}) ?(%|por ciento)", despues)
        if pct:
            valor = int(pct[1])
        elif re.search(r"mitad|medio", despues):
            valor = 50
        elif re.search(r"termin|listo|lista|complet", antes) or re.search(r"termin|listo|lista|complet", despues):
            valor = 100
        elif avances and re.fullmatch(r"[\s,y]*(el |los )?", antes[-12:]):
            valor = avances[-1].porcentaje_acumulado  # «terminamos el 201 y el 202»
        else:
            return obras.Lectura(estado="revisar", avances=[], incidencia=incidencia)
        if valor > 100:
            return obras.Lectura(estado="revisar", avances=[], incidencia=incidencia)
        avances.append(obras.Avance(departamento=n[0], porcentaje_acumulado=valor))
        desde = n.end()
    if not avances and not incidencia:
        return obras.Lectura(estado="otro", avances=[], incidencia="")
    return obras.Lectura(estado="claro", avances=avances, incidencia=incidencia[:1].upper() + incidencia[1:])


# --- Mensajes -------------------------------------------------------------
def _carpeta() -> Path:
    return Path(config.ARCHIVOS_DIR) / "demo"


def media(media_id: str) -> tuple[bytes, str]:
    """Resuelve los archivos con id sim-… que guardó la demo."""
    if not re.fullmatch(r"sim-[0-9a-f]{32}", media_id):
        raise ValueError("Archivo simulado desconocido")
    ruta = next(_carpeta().glob(f"{media_id}.*"))
    return ruta.read_bytes(), mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"


def mandar(tareas, como: str, texto="", contenido=b"", mime="") -> m.Hecho:
    tareas.add_task(_procesar, *recibir(QUIEN[como], texto, contenido, mime))
    return m.Hecho(mensaje="Enviado")


def recibir(tel: str, texto="", contenido=b"", mime="") -> tuple[dict, str]:
    """Deja el mensaje recibido, igual que el webhook. Falta procesarlo."""
    msg = {"id": f"sim-{uuid4().hex}", "from": tel}
    ruta = None
    if contenido:
        tipo = mime.split(";")[0].strip().lower()
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(tipo)
        clase = "image"
        if not ext and tipo.startswith("audio/"):
            ext, clase = transcriptor.extension_audio(tipo), "audio"
        if not ext:
            raise HTTPException(415, "Adjunta una foto (JPG, PNG o WebP) o un audio.")
        _carpeta().mkdir(parents=True, exist_ok=True)
        ruta = _carpeta() / f"{msg['id']}.{ext}"
        ruta.write_bytes(contenido)
        msg |= {"type": clase, clase: {"id": msg["id"], "mime_type": tipo}}
        if texto and clase == "image":
            msg["image"]["caption"] = texto
    elif texto.strip():
        msg |= {"type": "text", "text": {"body": texto}}
    else:
        raise HTTPException(422, "Escribe un mensaje o adjunta un archivo.")
    with db.conexion() as con:  # igual que main.recibir
        db.marcar_visto(con, msg["id"])
        terreno.encolar(con, msg)
        registrar_entrada(con, msg)
        if ruta:
            con.execute("UPDATE conversaciones SET archivo=? WHERE id=?", (str(ruta), msg["id"]))
    return msg, sembrar.PERSONAS[tel][0]


async def _procesar(msg, nombre):
    from .. import main
    _simulado.set(True)
    await main.procesar_mensaje(msg, nombre)


def chat(_tel: str) -> m.Chat:
    # Con un jefe real, los avisos de los maestros le llegan a él: aquí se ven igual
    jefes = {p.responsable for p in obras.asignaciones(QUIEN["juan"], "responsable")} | {QUIEN["juan"]}

    otros = [t for t in sembrar.PERSONAS if t not in QUIEN.values()]

    def de(telefonos):
        marcas = ",".join("?" * len(telefonos))
        with db.conexion() as con:
            filas = con.execute(f"""SELECT * FROM conversaciones WHERE telefono IN ({marcas}) AND tipo!='panel'
                                    ORDER BY creado_en DESC LIMIT 60""", tuple(telefonos)).fetchall()
        return [m.MensajeChat(
            id=f["id"], direccion=f["direccion"], tipo=f["tipo"], texto=f["texto"], creado_en=f["creado_en"],
            foto=f"/panel/api/archivo/c{f['id']}" if f["archivo"] and f["tipo"] == "image" else None,
            quien=sembrar.PERSONAS[f["telefono"]][0] if f["telefono"] in otros else None)
            for f in reversed(filas)]

    return m.Chat(lectura="claude" if consultas.con_clave() and not _claude_fallo else "reglas",
                  luis=de([QUIEN["luis"]]), juan=de(sorted(jefes)), equipo=de(otros))


def dia() -> m.Dia:
    from . import simular
    lista, n = simular.pasos(), simular.paso_actual()
    chats = {tel: como for como, tel in QUIEN.items()}

    def paso(i):
        if not 0 <= i < len(lista):
            return None
        p = lista[i]
        return m.PasoDia(n=i + 1, hora=p["hora"], via=p["via"], texto=p["texto"], idea=p["idea"], obra=p["ver"],
                         quien="Catena" if p["via"] == "cierre" else sembrar.PERSONAS[p["quien"]][0],
                         chat=chats.get(p["quien"], "equipo"))

    return m.Dia(total=len(lista), hecho=paso(n - 1), siguiente=paso(n))


async def avanzar() -> m.Hecho:
    from . import simular
    token = _simulado.set(True)
    try:
        hizo = await simular.avanzar()
    finally:
        _simulado.reset(token)
    return m.Hecho(mensaje="Paso listo." if hizo else "El día ya terminó. Reinicia la demo para repetirlo.")


def noticia(tareas, cual: str) -> m.Hecho:
    """Un mensaje de Luis para presentar: bueno, malo o dudoso. Lo lee la IA; si no responde, se usa la lectura escrita aquí."""
    hasta = base.hoy() + timedelta((2 - base.hoy().weekday()) % 7 or 7)  # el próximo miércoles
    textos = {
        "buena": ("Jefe, terminamos el 202 y dejamos el 204 a la mitad", dict(avances=[
            dict(departamento="202", porcentaje_acumulado=100), dict(departamento="204", porcentaje_acumulado=50)])),
        "mala": (f"Nos cerraron el 204 y el piso 3 hasta el miércoles {hasta.day} incluido. No tenemos dónde trabajar", dict(avances=[], imprevistos=[
            dict(accion="nuevo", tipo="cancha", departamentos=["204", "301", "302", "303", "304"], hasta=hasta.isoformat())])),
        "dudosa": ("También terminamos el baño de arriba", dict(estado="revisar", avances=[])),
    }
    texto, lectura = textos[cual]

    async def correr(msg, nombre):
        guion.set({"lectura": {"estado": "claro", "incidencia": "", **lectura}})
        await _procesar(msg, nombre)

    tareas.add_task(correr, *recibir(QUIEN["luis"], texto))
    return m.Hecho(mensaje="Enviado")


def reiniciar() -> m.Hecho:
    sembrar.sembrar()
    return m.Hecho(mensaje="La demo volvió al principio.")


async def cierre() -> m.Hecho:
    from . import vigia
    await vigia.avisar(QUIEN["juan"], vigia.texto_cierre(QUIEN["juan"]))
    return m.Hecho(mensaje="Son las 18:00. Catena le mandó el cierre del día a Juan.")
