"""Lo que Katena hace con cada mensaje, paso a paso y mientras ocurre, para mostrarlo en el panel.

No inventa nada: cada paso lo anota el código que lo hizo, en el momento en que lo hizo. Si algo falla aquí, el mensaje
sigue su camino igual.
"""
import json
import logging
import re
from datetime import datetime, timedelta, timezone

from .. import db, obras
from . import base, datos, estimacion, imprevistos
from . import modelos as m
from .base import numero, pesos

log = logging.getLogger("panel")


def _seguro(f):
    def envuelta(*a, **k):
        try:
            return f(*a, **k)
        except Exception:
            log.exception("No se pudo anotar el proceso")
            return None
    return envuelta


def _cifras(v, e=None) -> dict:
    e = e or estimacion.estimar(v)
    return {"listo": v.listo, "trabado": v.trabado, "ganancia": e.dinero.utilidad if e.dinero else None,
            "termino": e.termino.isoformat() if e.termino else None, "avance": v.avance}


def _cambiar(id_: str, **campos):
    with db.conexion() as con:
        f = con.execute("SELECT datos FROM procesos WHERE id=?", (id_,)).fetchone()
        if f:
            con.execute("UPDATE procesos SET datos=?, actualizado_en=? WHERE id=?",
                        (json.dumps(json.loads(f[0]) | campos, ensure_ascii=False), base.utc(), id_))


@_seguro
def empezar(id_: str, obra: str, quien: str, texto: str, via: str | None = None, foto: str | None = None):
    plan = _plan(obra)
    v = datos.ver(plan) if plan else None
    if not v:
        return
    with db.conexion() as con:
        if not via:
            f = con.execute("SELECT tipo FROM conversaciones WHERE id=?", (id_,)).fetchone()
            via = "audio" if f and f[0] == "audio" else "texto"
        d = {"quien": quien, "texto": texto[:400], "via": via, "foto": foto, "pasos": [], "tono": None, "titulo": "", "lotes": [],
             "plata": None, "antes": _cifras(v), "despues": None,
             "edificio": [[x.lote, x.estado, x.pct] for x in v.lotes.values()], "conviene": None, "terminado": False}
        con.execute("INSERT OR REPLACE INTO procesos (id, obra, datos, creado_en, actualizado_en) VALUES (?, ?, ?, ?, ?)",
                    (id_, obra, json.dumps(d, ensure_ascii=False), base.utc(), base.utc()))


def _plan(codigo: str):
    with db.conexion() as con:
        f = con.execute("SELECT plan FROM obras WHERE obra=?", (codigo,)).fetchone()
    return obras.Plan.model_validate_json(f[0]) if f else None


@_seguro
def paso(id_: str, clave: str, titulo: str, detalle: str = ""):
    with db.conexion() as con:
        f = con.execute("SELECT datos FROM procesos WHERE id=?", (id_,)).fetchone()
    if f:
        _cambiar(id_, pasos=[*json.loads(f[0])["pasos"], {"clave": clave, "titulo": titulo, "detalle": detalle[:400], "en": base.utc()}])


@_seguro
def descartar(id_: str):
    """Era una conversación o una consulta: no le pasó nada a la obra."""
    with db.conexion() as con:
        con.execute("DELETE FROM procesos WHERE id=?", (id_,))


def entendido(plan, lectura) -> tuple[str, list[str]]:
    """En palabras, y los departamentos de los que habla."""
    partes, lotes = [], []
    for a in lectura.avances:
        partes.append(f"{a.departamento} {'terminado' if a.porcentaje_acumulado == 100 else f'al {a.porcentaje_acumulado}%'}")
        lotes.append(a.departamento)
    nombres = {"falta": "Alguien no va", "renuncia": "Alguien no sigue", "cancha": "No pueden entrar", "material": "Falta material",
               "parada": "Obra detenida", "rehacer": "Hay que rehacer"}
    cierra = {"cancha": "Ya pueden entrar", "material": "Llegó el material", "parada": "Vuelven a trabajar", "falta": "Vuelve quien faltaba"}
    for x in lectura.imprevistos:
        t = cierra.get(x.tipo, "Resuelto") if x.accion == "cerrar" else nombres[x.tipo]
        if x.departamentos:
            t += f": {estimacion.zona_dicha(plan.superficies, x.departamentos)}"
            lotes += x.departamentos
        if x.accion == "nuevo" and x.hasta and (h := imprevistos._fecha(x.hasta)):
            t += f", hasta {imprevistos.dia(h).removeprefix('el ')}"
        partes.append(t)
    if lectura.incidencia.strip() and not lectura.imprevistos:
        partes.append(lectura.incidencia.strip().rstrip("."))
    return ". ".join(partes) or "No queda claro qué pasó", list(dict.fromkeys(x for x in lotes if x in plan.superficies))


@_seguro
def leido(id_: str, plan, lectura):
    texto, lotes = entendido(plan, lectura)
    paso(id_, "entendio", "Leyó el mensaje" if lectura.estado == "revisar" else "Entendió el mensaje", texto)
    _cambiar(id_, lotes=lotes)


@_seguro
def revisado(id_: str, decision, objecion: str):
    """Por qué decidió lo que decidió. Con IA es su razón; sin ella, lo que comprobó el código."""
    detalle = (decision.por_que if decision else "") or (f"{objecion}." if objecion else "Los datos calzan con la obra y el contrato.")
    paso(id_, "reviso", "Lo comparó con la obra", detalle)


@_seguro
def resuelto(id_: str, plan, motivo: str, lectura, cambio, antes: dict | None, pregunta: str | None):
    """Qué cambió en la obra. Todavía falta avisarle al jefe."""
    v = datos.ver(plan)
    if not v:
        return
    e = estimacion.estimar(v)
    a, d = antes["estimacion"] if antes else e, e
    plata = d.dinero.utilidad - a.dinero.utilidad if a.dinero and d.dinero else None
    dias = (d.dias or 0) - (a.dias or 0)
    with db.conexion() as con:
        f = con.execute("SELECT incremento FROM reportes WHERE mensaje=?", (id_,)).fetchone()
    m2 = (f[0] or 0) / 100 if f else 0
    abre = [x for x in lectura.imprevistos if x.accion == "nuevo"] if lectura else []
    conviene = None
    if "corte anterior" in motivo:
        bruto = next((pesos(x.bruto) for x in datos._frenados(v)), "")
        paso(id_, "calculo", "Revisó los cobros anteriores", f"Ese departamento ya se cobró{f': {bruto} que no correspondían' if bruto else ''}.")
        tono, titulo = "freno", "Frenó un cobro repetido"
    elif motivo or (pregunta and not (lectura.avances or lectura.incidencia.strip() or (cambio and cambio["hechos"]))):
        tono, titulo = "duda", "Preguntó antes de anotar"
    else:
        partes = []
        if m2 > 0:
            partes.append(f"{numero(round(m2, 2))} m² más instalados")
        elif m2 < 0:
            partes.append(f"{numero(round(-m2, 2))} m² menos por la corrección")
        if v.trabado > (antes or {}).get("trabado", v.trabado):
            partes.append(f"{pesos(v.trabado - antes['trabado'])} por cobrar cuando llegue la foto")
        if dias > 0:
            partes.append(f"{estimacion.n_dias(dias)} más de trabajo")
        if plata and abs(plata) >= 1000 and (abre or m2 <= 0):
            verbo = ("La ganancia baja" if plata < 0 else "La ganancia sube") if m2 < 0 and not abre else "Cuesta" if plata < 0 else "Recupera"
            partes.append(f"{verbo} {pesos(abs(plata))}")
        sigue = imprevistos.si_sigue({"v": v, "tocados": cambio["tocados"], "antes": a, "despues": d}) if cambio else None
        if sigue and sigue["plazos"]:
            partes.append("Falta saber hasta cuándo: " + ", ".join(
                f"con {estimacion.n_dias(x['dias'])} cuesta {pesos(x['cuesta'])}" for x in sigue["plazos"]))
        paso(id_, "calculo", "Calculó el efecto", ". ".join(partes) + "." if partes else "No cambia la fecha ni la plata.")
        mala = bool(abre) or (lectura.incidencia.strip() and not lectura.avances)
        tono = "mala" if mala else "buena"
        titulo = ("Problema anotado" if abre or lectura.incidencia.strip() else "Corrección anotada" if m2 < 0 else "Avance anotado") if mala or lectura.avances else "Problema resuelto"
        if cambio and cambio.get("propuesta"):
            from . import recomendar
            r = recomendar.para_aviso(plan.responsable, plan.codigo)
            if r:
                conviene = r.model_dump(mode="json")
                paso(id_, "recomienda", "Buscó qué conviene", f"{r.corto} Recupera {pesos(r.mejora)}.")
    if tono == "duda" and not pregunta:
        from . import entrada
        pregunta = next(iter(re.findall(r"¿[^?]+\?", entrada.para_maestro(plan, motivo, lectura, cambio))), None)
    if pregunta:
        paso(id_, "pregunto", "Le preguntó al maestro", pregunta)
    _cambiar(id_, tono=tono, titulo=titulo, plata=plata if tono in ("buena", "mala") else None, despues=_cifras(v, e), conviene=conviene)


@_seguro
def cerrar(id_: str, plan, aviso: str | None):
    """`aviso` es lo que se le mandó al jefe. Aquí va solo el titular: el resto ya está en los pasos anteriores."""
    if aviso:
        titular = re.sub(r"[^\w\s.,;:¿?¡!«»%$-]", "", aviso.strip().split("\n")[0]).strip()
        paso(id_, "aviso", f"Le avisó a {datos.nombre(plan.responsable).split()[0]} por WhatsApp", f"«{titular}»")
    _cambiar(id_, terminado=True)


@_seguro
def suceso(obra: str, quien: str, titulo: str, texto: str, tono="buena", lotes=(), antes: dict | None = None, pasos=(), via="panel",
           foto: str | None = None, id_: str | None = None):
    """Algo que ya pasó y no vino de un mensaje leído por la IA: una foto, una aprobación, un cambio de gente."""
    v = datos.ver(_plan(obra))
    id_ = id_ or f"s-{obra}-{base.utc()}"
    empezar(id_, obra, quien, texto, via=via, foto=foto)
    for clave, t, detalle in pasos:
        paso(id_, clave, t, detalle)
    _cambiar(id_, tono=tono, titulo=titulo, lotes=list(lotes), antes=antes or _cifras(v), despues=_cifras(v), terminado=True)


@_seguro
def cifras_de(obra: str) -> dict | None:
    v = datos.ver(_plan(obra))
    return _cifras(v) if v else None


# --- Para el panel --------------------------------------------------------
def vivo(tel: str) -> m.Vivo:
    vistas = datos.mis_obras(tel)
    vistas.sort(key=lambda v: v.codigo != "boldos")
    codigos = [v.codigo for v in vistas]
    desde = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    with db.conexion() as con:
        filas = con.execute(f"""SELECT * FROM procesos WHERE obra IN ({','.join('?' * len(codigos))}) AND creado_en>=?
                                ORDER BY creado_en DESC LIMIT 8""", (*codigos, desde)).fetchall() if codigos else []
        vigentes = {f[0] for f in con.execute("SELECT id FROM propuestas WHERE telefono=?", (tel,))}
    cortos = {v.codigo: v.corto for v in vistas}
    leidos = [json.loads(f["datos"]) for f in filas]
    for d in leidos:  # lo que ya se hizo no se ofrece de nuevo
        if d["conviene"] and d["conviene"]["id"] not in vigentes:
            d["conviene"]["id"] = None
    return m.Vivo(
        hoy=base.hoy(), jefe=datos.nombre(tel).split()[0],
        obras=[m.ObraViva(codigo=v.codigo, nombre=v.nombre, corto=v.corto, plazo=v.plazo, fecha_corte=v.fecha_corte, contrato=v.termino,
                          departamentos=[m.Casilla(lote=x.lote, piso=x.piso, estado=x.estado, pct=x.pct) for x in v.lotes.values()],
                          cifras=m.Cifras(**_cifras(v))) for v in vistas],
        sucesos=[m.Suceso(id=f["id"], obra=f["obra"], corto=cortos[f["obra"]], creado_en=f["creado_en"], **d) for f, d in zip(filas, leidos)])
