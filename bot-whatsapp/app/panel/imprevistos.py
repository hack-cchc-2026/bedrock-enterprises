"""De un mensaje a un cambio en la estimación.

La IA solo propone (obras.Aviso). Aquí el código revisa que las personas, zonas y fechas existan, lo
anota, vuelve a estimar y redacta: al maestro sin montos, al jefe con días y plata. Lo último se puede anular.
"""
import json
import logging
import re
from dataclasses import replace
from datetime import date, timedelta

from .. import db, evaluacion, motor, obras
from . import base, datos, estimacion
from .base import numero, pesos

log = logging.getLogger("panel")

DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()
VIGENCIA = 12 * 3600  # segundos que se recuerda una pregunta
UN_DIA = timedelta(1)


def dia(d: date) -> str:
    n = (d - base.hoy()).days
    return {0: "hoy", 1: "mañana", -1: "ayer"}.get(n) or f"el {DIAS[d.weekday()]} {d.day} de {base.MESES[d.month - 1]}"


def rango(desde: date, hasta: date) -> str:
    if desde == hasta:
        return dia(desde)
    return f"desde {dia(desde)} hasta {dia(hasta)}".replace("desde el", "del").replace("hasta el", "al")


# --- La pregunta que quedó pendiente --------------------------------------
def pendiente(tel: str, tipo: str | None = None, dura=VIGENCIA) -> dict | None:
    with db.conexion() as con:
        f = con.execute("SELECT * FROM chat_pendiente WHERE telefono=?", (tel,)).fetchone()
    if not f or (tipo and f["tipo"] != tipo) or (base.ahora() - base.local(f["creado_en"])).total_seconds() > dura:
        return None
    return {**f, "datos": json.loads(f["datos"])}


def recordar(tel: str, tipo: str, obra: str | None, datos_: dict):
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO chat_pendiente VALUES (?, ?, ?, ?, ?)",
                    (tel, tipo, obra, json.dumps(datos_, ensure_ascii=False), base.utc()))


def olvidar(tel: str):
    with db.conexion() as con:
        con.execute("DELETE FROM chat_pendiente WHERE telefono=?", (tel,))


def foto_pendiente(tel: str, texto: str) -> str | None:
    """«202» después de «¿de qué departamento es la foto?»."""
    p = pendiente(tel, "foto")
    n = re.fullmatch(r"\W*(?:(?:es |era )?(?:del|de|el|la|depto\.?|departamento)\s+)*(\d{3,4})\W*", texto.strip().lower())
    if not p or not n:
        return None
    from . import acciones
    respuesta = acciones.guardar_evidencia(tel, p["datos"]["mensaje"], p["datos"]["archivo"], n[1], confirmado=True)
    if respuesta.startswith("Listo"):
        olvidar(tel)
    return respuesta


# --- Lo que necesita la IA para entender «el piso 3» o «el miércoles» -----
def calendario() -> str:
    hoy = base.hoy()
    return (f"Hoy es {DIAS[hoy.weekday()]} {hoy.isoformat()}. Próximos días: "
            + ", ".join(f"{DIAS[(hoy + n * UN_DIA).weekday()]} {(hoy + n * UN_DIA).isoformat()}" for n in range(1, 8)) + ".")


def _equipo(codigo: str) -> dict[str, str]:
    with db.conexion() as con:
        return {f["telefono"]: f["nombre"] or "" for f in con.execute(
            """SELECT e.telefono, p.nombre FROM equipo e LEFT JOIN personas p USING (telefono)
               WHERE e.obra=:o AND e.rol='maestro'
               UNION SELECT persona, nombre FROM imprevistos WHERE obra=:o AND tipo='refuerzo' AND grupo IS NOT NULL
                   AND desde<=:h AND hasta>=:h""", {"o": codigo, "h": base.hoy().isoformat()})}


def abiertos(codigo: str) -> list[dict]:
    with db.conexion() as con:
        return [{**f, "lotes": json.loads(f["lotes"])} for f in con.execute(
            "SELECT * FROM imprevistos WHERE obra=? AND tipo IN ('falta','renuncia','cancha','material','parada')"
            " AND (hasta IS NULL OR hasta>=?)", (codigo, base.hoy().isoformat()))]


def contexto(plan: obras.Plan, tel: str, con_pregunta=True) -> str:
    pisos = {}
    for lote in sorted(plan.superficies):
        pisos.setdefault(lote[:-2] or "0", []).append(lote)
    equipo = _equipo(plan.codigo)
    t = (f"\n{calendario()}\nDepartamentos: " + "; ".join(f"piso {p}: {', '.join(x)}" for p, x in pisos.items())
         + f".\nEscribe: {equipo.get(tel) or 'un maestro'}. Cuadrilla: {', '.join(x for x in equipo.values() if x)}.")
    if activos := abiertos(plan.codigo):
        t += "\nImprevistos abiertos: " + "; ".join(
            f"{f['tipo']}" + (f" de {equipo.get(f['persona'], '')}" if f["persona"] else "")
            + (f" en {', '.join(f['lotes'])}" if f["lotes"] else "") + (f" ({f['motivo']})" if f["motivo"] else "")
            for f in activos) + "."
    with db.conexion() as con:
        ultimo = obras.ultimo_reporte(con, plan.codigo, tel)
    if ultimo:
        t += (f"\nSu último reporte anotado: «{ultimo['original'][:300]}» ("
              + ", ".join(f"{x} pasó de {a}% a {b}%" for x, (a, b) in ultimo["lotes"].items()) + ").")
    p = pendiente(tel, "imprevisto") if con_pregunta else None
    if p and p["obra"] == plan.codigo:
        t += (f"\nConversación a medias. El maestro dijo: «{p['datos']['texto']}». Se entendió: "
              f"{json.dumps(p['datos']['lectura'], ensure_ascii=False)}. Katena le preguntó: «{p['datos']['pregunta']}». Si el "
              "mensaje nuevo responde eso, junta las dos cosas y devuelve la lectura completa, con estado claro si ya se entiende: "
              "los departamentos pueden venir de lo que dijo antes. Si habla de otra cosa, lee solo el mensaje nuevo.")
    return t


HASTA_CUANDO = {"cancha": "¿Hasta qué día no pueden entrar? Si no saben, escribe «no sé».",
                "material": "¿Qué día llega el material? Si no saben, escribe «no sé».",
                "parada": "¿Hasta qué día no se puede trabajar? Si no saben, escribe «no sé»."}


# --- Validar y anotar -----------------------------------------------------
class Duda(Exception):
    """Falta un dato. El texto es la pregunta para la persona."""


def _fecha(texto: str | None) -> date | None:
    try:
        return date.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def _persona(v, quien: str, dicho: str) -> str:
    equipo, limpio = _equipo(v.codigo), _limpio(dicho)
    if limpio in ("yo", ""):
        if quien in equipo:
            return quien
        raise Duda("¿De quién hablas?")
    calzan = [t for t, n in equipo.items() if _limpio(n) == limpio or limpio.split()[0] == (_limpio(n).split() or [""])[0]]
    if len(calzan) != 1:
        nombres = ", ".join(n for n in equipo.values() if n)
        raise Duda(f"No encuentro a «{dicho}» en esta obra. ¿Quién es? Están: {nombres}.")
    return calzan[0]


def _limpio(t):
    from .consultas import limpio
    return limpio(t).strip()


def _zona(v, a: obras.Aviso, texto: str | None) -> list[str]:
    lotes = sorted(set(a.departamentos))
    if not lotes:
        raise Duda("¿Qué departamentos no están disponibles?")
    # La IA puede pasar «piso 3» a sus departamentos, pero no inventar uno que nadie nombró
    if texto is not None and not re.search(r"\bpisos?\b", _limpio(texto)):
        # «Es hasta el miércoles» habla de la zona que ya está anotada
        anotados = {x for f in abiertos(v.codigo) if f["tipo"] == "cancha" for x in f["lotes"]}
        lotes = [x for x in lotes if datos.menciona(texto, x) or x in anotados]
    if not lotes or not set(lotes) <= v.lotes.keys():
        raise Duda(f"Uno de esos departamentos no está en {v.corto}. ¿Cuáles son?")
    return [x for x in lotes if v.lotes[x].pct < 100]


def _fila(v, quien: str, a: obras.Aviso, texto: str | None) -> dict | None:
    """Los datos revisados. None si no hay nada que anotar."""
    hoy = base.hoy()
    desde, hasta = _fecha(a.desde) or hoy, _fecha(a.hasta)
    if not v.inicio <= desde <= hoy + timedelta(120) or (hasta and not desde <= hasta <= hoy + timedelta(365)):
        raise Duda("No me quedaron claras las fechas. ¿Desde qué día y hasta cuándo?")
    f = {"tipo": a.tipo, "persona": None, "nombre": "", "lotes": [], "desde": desde.isoformat(),
         "hasta": hasta and hasta.isoformat(), "m2": None, "costo": None, "motivo": a.motivo.strip()[:200]}
    if a.tipo in ("falta", "renuncia"):
        f["persona"] = _persona(v, quien, a.persona)
        if a.tipo == "renuncia":
            f["hasta"] = None
        elif not hasta and not a.sin_fecha:
            f["hasta"] = f["desde"]  # «mañana no puedo ir» es ese día
    elif a.tipo == "cancha":
        f["lotes"] = _zona(v, a, texto)
        if not f["lotes"]:
            return None
    elif a.tipo == "material":
        if a.detiene == "no":
            return None
        if a.detiene != "si":
            raise Duda("¿Pueden seguir trabajando en otra cosa, o están parados por eso?")
    elif a.tipo == "rehacer":
        if not a.m2:
            raise Duda("¿Cuántos m² hay que rehacer?")
        total = sum(x.m2 for x in v.lotes.values())
        if a.m2 > total:
            raise Duda("Esos m² son más que toda la obra. ¿Cuántos hay que rehacer?")
        f |= {"m2": a.m2, "hasta": f["desde"], "lotes": [x for x in a.departamentos if x in v.lotes]}
    return f


def _igual(f: dict, nueva: dict) -> bool:
    return f["tipo"] == nueva["tipo"] and f["persona"] == nueva["persona"] and (
        f["tipo"] != "cancha" or bool(set(f["lotes"]) & set(nueva["lotes"])))


class Cambio:
    """Escribe y recuerda cómo estaba todo, para poder anularlo."""

    def __init__(self, con, v, quien, mensaje):
        self.con, self.v, self.quien, self.mensaje = con, v, quien, mensaje
        self.nuevos, self.antes, self.frentes, self.problemas = [], [], [], []

    def crear(self, f, mensaje=None, quien=None) -> int:
        id_ = self.con.execute(
            """INSERT INTO imprevistos (obra, tipo, persona, nombre, lotes, desde, hasta, m2, costo, motivo, creado_en, mensaje, quien)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (self.v.codigo, f["tipo"], f["persona"], f["nombre"], json.dumps(f["lotes"]), f["desde"], f["hasta"], f["m2"],
             f["costo"], f["motivo"], base.utc(), mensaje or self.mensaje, quien or self.quien)).lastrowid
        self.nuevos.append(id_)
        return id_

    def guardar_antes(self, id_):
        if id_ not in self.nuevos and all(x["id"] != id_ for x in self.antes):
            self.antes.append(dict(self.con.execute("SELECT * FROM imprevistos WHERE id=?", (id_,)).fetchone()))

    def poner(self, id_, **campos):
        self.guardar_antes(id_)
        self.con.execute(f"UPDATE imprevistos SET {', '.join(c + '=?' for c in campos)} WHERE id=?", (*campos.values(), id_))

    def cerrar(self, f: dict, lotes: list[str] | None = None):
        """Deja de contar desde hoy. Si solo se abrieron algunos departamentos, los otros siguen cerrados."""
        ayer, hoy = (base.hoy() - UN_DIA).isoformat(), base.hoy().isoformat()
        quedan = [x for x in f["lotes"] if x not in lotes] if lotes else []
        if f["desde"] >= hoy:
            self.guardar_antes(f["id"])
            if quedan:
                self.con.execute("UPDATE imprevistos SET lotes=? WHERE id=?", (json.dumps(quedan), f["id"]))
            else:
                self.con.execute("DELETE FROM imprevistos WHERE id=?", (f["id"],))
        else:
            self.poner(f["id"], hasta=ayer)
            if quedan:
                self.crear({**f, "lotes": quedan, "desde": hoy}, f["mensaje"], f["quien"])
        if f["mensaje"] and not quedan:
            for p in self.con.execute("SELECT id FROM problemas WHERE mensaje=? AND resuelto_en IS NULL", (f["mensaje"],)).fetchall():
                self.problemas.append(p["id"])
                self.con.execute("UPDATE problemas SET resuelto_en=?, resuelto_por=? WHERE id=?", (base.utc(), self.quien, p["id"]))

    def desbloquear(self, lotes):
        for x in lotes:
            f = self.con.execute("SELECT * FROM frentes WHERE obra=? AND lote=? AND bloqueado=1", (self.v.codigo, x)).fetchone()
            if f:
                self.frentes.append(x)
                self.con.execute("UPDATE frentes SET bloqueado=0 WHERE obra=? AND lote=?", (self.v.codigo, x))

    def hubo(self):
        return self.nuevos or self.antes or self.frentes

    def datos(self):
        return {"nuevos": self.nuevos, "antes": self.antes, "frentes": self.frentes, "problemas": self.problemas}


def _aplicar_uno(c: Cambio, a: obras.Aviso, f: dict | None, activos: list[dict]) -> str | None:
    """Devuelve qué pasó, en palabras. None si no cambió nada."""
    v = c.v
    if a.accion == "cerrar":
        persona = f["persona"] if f else None
        calzan = [x for x in activos if x["tipo"] == a.tipo and (not persona or x["persona"] == persona)
                  and (a.tipo != "cancha" or not a.departamentos or set(x["lotes"]) & set(a.departamentos))]
        for x in calzan:
            c.cerrar(x, a.departamentos if a.tipo == "cancha" else None)
        if a.tipo == "cancha":
            antes = len(c.frentes)
            c.desbloquear(a.departamentos or [])
            if not calzan and len(c.frentes) == antes:
                return None
            return "Ya hay cancha" + (f": {estimacion.zona_dicha(v.plan.superficies, a.departamentos)}" if a.departamentos else "")
        if not calzan:
            return None
        return {"falta": "Vuelve {q}", "renuncia": "{q} sigue en la obra", "material": "Llegó el material",
                "parada": "Se puede trabajar de nuevo"}.get(a.tipo, "Resuelto").format(q=datos.nombre(persona) if persona else "el maestro")
    previo = next((x for x in activos if _igual(x, f)), None) if a.tipo != "rehacer" else None
    if previo:  # lo mismo con más detalle, como «es hasta el miércoles»
        lotes = sorted(set(previo["lotes"]) | set(f["lotes"]))
        if (f["hasta"] or previo["hasta"], lotes) == (previo["hasta"], previo["lotes"]):
            return None
        c.poner(previo["id"], hasta=f["hasta"] or previo["hasta"], lotes=json.dumps(lotes))
        f = {**previo, "hasta": f["hasta"] or previo["hasta"], "lotes": lotes}
        if f["hasta"] != previo["hasta"]:  # sin esto, un cierre que se acorta parece un problema nuevo
            return f"{frase(f, v)} ({'antes, hasta ' + dia(_fecha(previo['hasta'])) if previo['hasta'] else 'antes no tenía fecha'})"
    else:
        if f["tipo"] == "cancha":  # si el jefe ya los bloqueó y no hay fecha nueva, no se anotan dos veces
            cerrados = {r[0] for r in c.con.execute("SELECT lote FROM frentes WHERE obra=? AND bloqueado=1", (v.codigo,))}
            if not f["hasta"] and set(f["lotes"]) <= cerrados:
                return None
        c.crear(f)
    return frase(f, v)


def frase(f: dict, v) -> str:
    que = estimacion.TITULO[f["tipo"]].format(
        quien=f["nombre"] or (datos.nombre(f["persona"]) if f["persona"] else "un maestro"), zona=estimacion.zona_dicha(v.plan.superficies, f["lotes"]),
        m2=numero(f["m2"] or 0))
    if f["tipo"] in ("falta", "refuerzo"):
        que = que.replace("Faltó", "No va").replace("Entró", "Entra")
    que = que.replace("Faltó material", "Falta material")
    desde, hasta = date.fromisoformat(f["desde"]), _fecha(f["hasta"])
    if f["tipo"] == "rehacer":
        return que
    if hasta == desde:
        return f"{que}, {dia(desde)}"
    if not hasta:
        return f"{que}, desde {dia(desde)}" + ("" if f["tipo"] in motor_siguen() else ", sin fecha de término")
    return f"{que}, {rango(desde, hasta)}"


def motor_siguen():
    return motor.SIGUEN


def registrar(plan: obras.Plan, quien: str, mensaje: str | None, avisos: list[obras.Aviso], texto: str | None = None):
    """(qué cambió, pregunta, estimación antes y después, para anular). texto=None es el dueño desde el chat."""
    v, hechos, pregunta = datos.ver(plan), [], None
    if not v:
        return None
    antes, activos, listos = estimacion.estimar(v), abiertos(plan.codigo), []
    previa = pendiente(quien, "imprevisto")
    base_texto = None if texto is None else texto + " " + (previa["datos"]["texto"] if previa else "")
    for a in avisos:
        try:
            if a.accion == "cerrar":
                persona = {"persona": _persona(v, quien, a.persona)} if a.tipo in ("falta", "renuncia") else None
                if a.tipo == "cancha" and not set(a.departamentos) <= v.lotes.keys():
                    raise Duda(f"Uno de esos departamentos no está en {v.corto}. ¿Cuáles son?")
                listos.append((a, persona))
            elif f := _fila(v, quien, a, base_texto):
                listos.append((a, f))
        except Duda as e:
            pregunta = pregunta or str(e)
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        c = Cambio(con, v, quien, mensaje)
        for a, f in listos:
            if hecho := _aplicar_uno(c, a, f, activos):
                hechos.append(hecho)
                # Se anota igual, pero sin fecha no se puede saber cuánto cuesta
                if texto is not None and f and a.accion == "nuevo" and a.tipo in HASTA_CUANDO and not f["hasta"] and not a.sin_fecha:
                    pregunta = pregunta or HASTA_CUANDO[a.tipo]
    v = datos.ver(plan)
    return {"v": v, "hechos": hechos, "pregunta": pregunta, "antes": antes,
            "despues": estimacion.estimar(v) if c.hubo() else antes, "deshacer": c.datos() if c.hubo() else None,
            "sin_fecha": any(a.sin_fecha for a, _ in listos), "tocados": {*c.nuevos, *(x["id"] for x in c.antes)}}


# --- Lo que se le dice a cada uno -----------------------------------------
def al_maestro(r: dict) -> str:
    """Nunca lleva montos."""
    lineas = [f"Anotado en *{r['v'].corto}*: {h}." for h in r["hechos"]]
    if r["hechos"]:
        lineas.append("Le avisé a tu jefe.")
    if not lineas and not r["pregunta"] and r["sin_fecha"]:
        return "Bien. Avísame apenas sepas la fecha."
    return "\n".join(lineas)


def filas(v, a, d) -> list[dict]:
    """Antes y ahora de la obra."""
    f = []
    if a.dinero and d.dinero:
        f.append({"nombre": "Ganancia", "antes": estimacion.gana(a.dinero.utilidad), "ahora": estimacion.gana(d.dinero.utilidad),
                  "nota": f"Al partir esperabas {estimacion.gana(d.dinero.plan)}"})
    if a.termino and d.termino:
        f.append({"nombre": "Término", "antes": estimacion.fecha(a.termino), "ahora": estimacion.fecha(d.termino),
                  "nota": f"El contrato dice {estimacion.fecha(v.termino)}"})
    return f


def numeros(v, a, d) -> list[str]:
    return [f"{x['nombre']}: antes {x['antes']}, ahora *{x['ahora']}*" if x["antes"] != x["ahora"] else
            f"{x['nombre']}: {x['ahora']}, igual que antes" for x in filas(v, a, d)]


def significa(a, d) -> tuple[str, str]:
    """(título con color, explicación)."""
    ca, cd = estimacion.cifras(a), estimacion.cifras(d)
    if not d.termino and a.termino:
        return "🔴 *Grave*", "No queda nadie que instale. Así la obra no termina."
    if not ca or not cd:
        dias = (d.dias or 0) - (a.dias or 0)
        return ("🟡 *Ojo con la fecha*", f"La obra necesita {dias} día{'s' if dias > 1 else ''} más de trabajo.") if dias > 0 else (
            "🟢 *Sin problema*", "No cambia la fecha de término.")
    x = evaluacion.cambio(ca, cd)
    return f"{estimacion.CIRCULO[x.nivel]} *{x.titulo}*", x.detalle


def que_hacer(r: dict, hay_medida=False) -> list[str]:
    """Pasos concretos según lo que está abierto."""
    v, d, dias = r["v"], r["despues"], (r["despues"].dias or 0) - (r["antes"].dias or 0)
    hoy, lista = base.hoy().isoformat(), []
    if dias < 0:
        return []
    nuevos = [f for f in abiertos(v.codigo) if f["id"] in r["tocados"]]
    tipos = {f["tipo"] for f in nuevos}
    if "cancha" in tipos:
        cerrados = {x for f in nuevos for x in f["lotes"]}
        libres = sorted((x for x in v.lotes.values() if x.pct < 100 and x.estado != "bloqueado" and x.lote not in cerrados),
                        key=lambda x: (-x.pct, x.lote))
        if libres or not hay_medida:
            lista.append(f"Que sigan en el {' y el '.join(x.lote for x in libres[:2])}." if libres else
                         "No queda otro departamento donde seguir. Aprovecha esos días en otra obra si puedes.")
        if dias > 0:
            lista.append("Pide más plazo a la constructora: la zona la entrega ella. Quedó anotado desde qué día falta.")
    if "material" in tipos and d.dinero and d.dinero.dia_parado:
        lista.append(f"Consigue el material antes: cada día que adelantes te ahorra {pesos(d.dinero.dia_parado)}.")
    if "parada" in tipos:
        lista.append("Si la causa es de la constructora, pídele más plazo. Quedó anotado desde qué día.")
        if d.dinero and d.dinero.dia_parado and any(not f["hasta"] and f["desde"] <= hoy for f in nuevos):
            lista.append(f"Cada día que siga así te cuesta {pesos(d.dinero.dia_parado)}.")
    if dias > 0 and not hay_medida and tipos & {"falta", "renuncia"}:
        with db.conexion() as con:
            m2 = sum(f[0] or 0 for p in nuevos if p["persona"] for f in con.execute(
                "SELECT m2_dia FROM rendimientos WHERE obra=? AND telefono=?", (v.codigo, p["persona"])))
        lista.append("Busca un reemplazo" + (f" que haga unos {numero(m2)} m² por día" if m2 else "") + " para mantener la fecha.")
    if any(h.startswith("Rehacer") for h in r["hechos"]):
        lista.append("Si el daño no fue de ustedes, pide que te paguen esos m².")
    return lista


def si_sigue(r: dict) -> dict | None:
    """Lo que se anotó sin fecha de término solo cuenta hasta hoy. Aquí, cuánto costaría si sigue 1 o 5 días más."""
    sin_fin = {str(f["id"]) for f in abiertos(r["v"].codigo) if f["id"] in r["tocados"] and not f["hasta"] and f["tipo"] != "renuncia"}
    if not sin_fin or not r["antes"].dinero or not r["despues"].dinero:
        return {"plazos": []} if sin_fin else None
    o, factor, plazos = estimacion.cargar(r["v"])[0], None, []
    factor = motor.estimar(o).factor
    for n in (1, 5):
        d, faltan = o.hoy, n
        while faltan:
            d += UN_DIA
            faltan -= motor.se_trabaja(o, d)
        x = motor.correr(o, tuple(replace(i, hasta=d) if i.id in sin_fin else i for i in o.imprevistos), factor)
        if x:
            plazos.append({"dias": n, "cuesta": r["antes"].dinero.utilidad - x.utilidad, "utilidad": x.utilidad,
                           "termino": estimacion.fecha(x.termino)})
    return {"plazos": plazos}


def detalle(quien: str, r: dict, extra_que=(), extra_num=(), extra_hacer=(), problema=False, conviene=None) -> dict:
    """Todo lo que se sabe del aviso. WhatsApp muestra lo esencial y la página, completo."""
    a, d = r["antes"], r["despues"]
    titulo, explica = significa(a, d)
    if problema and titulo.startswith("🟢"):
        titulo = "🟡 *Avanzaron, pero hay un problema*" if extra_num else "🟡 *Hay un problema*"
    sigue, filas_ = si_sigue(r), filas(r["v"], a, d)
    if sigue is not None:
        titulo = titulo if titulo.startswith("🔴") else "🟡 *Falta saber hasta cuándo*"
        explica = "Nadie ha dicho cuándo se resuelve, así que la estimación solo cuenta los días perdidos hasta hoy."
        antes = estimacion.gana(a.dinero.utilidad) if a.dinero else ""
        if sigue["plazos"]:
            peor = sigue["plazos"][-1]
            explica += (" Cada día que pase le quita ganancia a esta obra." if peor["cuesta"] > 0 else
                        " Aunque siga 5 días de trabajo más, no pierdes plata: hay otros departamentos donde avanzar.")
        filas_ = [x for x in filas_ if x["antes"] != x["ahora"]] + [
            {"nombre": f"Ganancia si sigue {estimacion.n_dias(p['dias'])} de trabajo más", "antes": antes,
             "ahora": estimacion.gana(p["utilidad"]), "nota": f"Terminarían el {p['termino']}"} for p in sigue["plazos"]]
    circulo, titulo = titulo.split(" ", 1)
    plata = d.dinero.utilidad - a.dinero.utilidad if a.dinero and d.dinero else None
    return {"nivel": next(k for k, x in estimacion.CIRCULO.items() if x == circulo), "titulo": titulo.strip("*"), "quien": quien,
            "que": [*extra_que, *r["hechos"]], "significa": explica,
            "numeros": [*extra_num, *filas_], "plata": plata, "sigue": sigue,
            "gana": a.dinero.utilidad if a.dinero else 0,
            "parte": abs(plata) / a.dinero.utilidad if plata and a.dinero.utilidad > 0 else None,
            "tarde": d.desfase if (d.desfase or 0) > 0 and (d.desfase or 0) > (a.desfase or 0) else 0,
            "conviene": conviene.model_dump(mode="json") if conviene else None,
            "hacer": [*extra_hacer, *que_hacer(r, bool(conviene))]}


def corto(x: dict, enlace: str | None = None) -> str:
    """Lo que se alcanza a leer en la notificación: qué tan grave, qué pasó, cuánto y qué hacer."""
    que = "; ".join(x["que"])
    lineas = [f"{estimacion.CIRCULO[x['nivel']]} *{x['titulo']}*", f"{x['quien']}: {que[:180]}{'…' if len(que) > 180 else ''}."]
    if x["plata"]:
        parte = f", el {round(x['parte'] * 100) or 1}% de lo que ganas en esta obra" if x["parte"] and x["parte"] < 10 else ""
        lineas.append(f"{'Te cuesta' if x['plata'] < 0 else 'Ganas'} *{pesos(abs(x['plata']))}*{' más' if x['plata'] > 0 else ''}"
                      + (parte if x["plata"] < 0 else "") + "."
                      + (f" Terminan {estimacion.n_dias(x['tarde'])} tarde." if x["tarde"] else ""))
    elif x["tarde"]:
        lineas.append(f"Terminan {estimacion.n_dias(x['tarde'])} tarde.")
    if plazos := (x["sigue"] or {}).get("plazos"):
        uno, semana = plazos[0]["cuesta"], plazos[-1]["cuesta"]
        if semana > 0:
            parte = round(semana * 100 / x["gana"]) if x["gana"] > 0 else 0
            lineas.append((f"Con 1 día de trabajo perdido te cuesta *{pesos(uno)}*. Con 5, *{pesos(semana)}*" if uno > 0 and not x["plata"] else
                           f"Si sigue 5 días de trabajo más, te cuesta *{pesos(semana)}*")
                          + (f", el {parte}% de lo que ganas en esta obra." if 0 < parte < 1000 else "."))
        else:
            lineas.append("Por ahora no te cuesta plata: pueden avanzar en otros departamentos.")
    if x["conviene"]:
        lineas.append(f"💡 {x['conviene']['corto']} Ganas *{pesos(x['conviene']['mejora'])}* más en total.")
    elif x["hacer"]:
        lineas.append(f"👉 {x['hacer'][0]}")
    return "\n".join(lineas) + (f"\n\nVer números y soluciones:\n{enlace}" if enlace else "")


# --- Anular lo último -----------------------------------------------------
def guardar_deshacer(tel: str, obra: str, datos_: dict) -> int:
    with db.conexion() as con:
        return con.execute("INSERT INTO deshacer (telefono, obra, datos, creado_en) VALUES (?, ?, ?, ?)",
                           (tel, obra, json.dumps(datos_, ensure_ascii=False), base.utc())).lastrowid


def _tocados(d: dict) -> set:
    return set(d["nuevos"]) | {f["id"] for f in d["antes"]}


def anular(tel: str, id_: int | None = None) -> str | None:
    """Deshace un cambio avisado al dueño: el del botón, o el último si escribió «anular».

    None si no hay ninguno de las últimas 24 horas, o si después del último mandó una boleta.
    """
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        filas = [{**f, "datos": json.loads(f["datos"])} for f in con.execute(
            "SELECT * FROM deshacer WHERE telefono=? ORDER BY id DESC LIMIT 50", (tel,))]
        p = next((f for f in filas if id_ is None or f["id"] == id_), None)
        if not p or (base.ahora() - base.local(p["creado_en"])).total_seconds() > 24 * 3600:
            return None
        if id_ is None:
            b = con.execute("SELECT max(recibido_en) FROM boletas WHERE telefono=? AND anulada=0", (tel,)).fetchone()[0]
            if b and base.local(b) > base.local(p["creado_en"]):
                return None
        if not con.execute("SELECT 1 FROM equipo WHERE obra=? AND telefono=? AND rol='responsable'", (p["obra"], tel)).fetchone():
            return None
        d = p["datos"]
        if any(f["id"] > p["id"] and _tocados(f["datos"]) & _tocados(d) for f in filas):
            return "Después de ese aviso hubo otro cambio sobre lo mismo. Anula primero el más nuevo."
        con.executemany("DELETE FROM imprevistos WHERE id=? AND obra IN (SELECT obra FROM equipo WHERE telefono=?"
                        " AND rol='responsable')", [(x, tel) for x in d["nuevos"]])
        for f in d["antes"]:
            con.execute(f"INSERT OR REPLACE INTO imprevistos ({', '.join(f)}) VALUES ({', '.join('?' * len(f))})", tuple(f.values()))
        con.executemany("UPDATE frentes SET bloqueado=1 WHERE obra=? AND lote=?", [(p["obra"], x) for x in d["frentes"]])
        con.executemany("UPDATE problemas SET resuelto_en=NULL, resuelto_por=NULL WHERE id=?", [(x,) for x in d["problemas"]])
        con.execute("DELETE FROM deshacer WHERE id=?", (p["id"],))
    from . import canales
    v = datos.ver(next(x for x in obras.asignaciones(tel, "responsable") if x.codigo == p["obra"]))
    e = estimacion.estimar(v)
    return f"{canales.titulo(v)}\nListo, quité ese aviso. La obra queda así:" + (
        f"\nGanancia: *{estimacion.gana(e.dinero.utilidad)}*" if e.dinero else "") + (
        f"\nTérmino: *{estimacion.fecha(e.termino)}*" if e.termino else "")


# --- Herramientas del dueño en el chat ------------------------------------
ESQUEMA = {
    "type": "object", "additionalProperties": False, "required": ["obra", "tipo"],
    "properties": {
        "obra": {"type": "string"},
        "tipo": {"type": "string", "enum": ["falta", "renuncia", "cancha", "material", "parada", "rehacer"],
                 "description": "falta: alguien no va unos días. renuncia: no sigue. cancha: zona no entregada. "
                                "material: falta y están parados. parada: no se puede trabajar en la obra"},
        "persona": {"type": "string", "description": "Nombre, en falta y renuncia"},
        "departamentos": {"type": "array", "items": {"type": "string"}, "description": "En cancha. Un piso son todos sus departamentos"},
        "desde": {"type": "string", "description": "AAAA-MM-DD. Si no lo dice, hoy"},
        "hasta": {"type": "string", "description": "AAAA-MM-DD, último día afectado. No lo inventes"},
        "m2": {"type": "number", "description": "En rehacer"},
        "motivo": {"type": "string"}}}


def _aviso(accion, d) -> obras.Aviso:
    return obras.Aviso(accion=accion, tipo=d["tipo"], persona=d.get("persona", ""), departamentos=d.get("departamentos", []),
                       desde=d.get("desde"), hasta=d.get("hasta"), m2=float(d["m2"]) if d.get("m2") else None,
                       detiene="si", sin_fecha=not d.get("hasta") and d["tipo"] != "falta", motivo=d.get("motivo", "")[:200])


def desde_chat(tel: str, accion: str, plan: obras.Plan, d: dict) -> str:
    r = registrar(plan, tel, None, [_aviso(accion, d)])
    if r["pregunta"]:
        return f"No se anotó nada. Falta un dato: {r['pregunta']}"
    if not r["deshacer"]:
        return "Eso ya estaba así. No cambió nada."
    guardar_deshacer(tel, plan.codigo, r["deshacer"])
    return corto(detalle("Quedó anotado", r)) + "\n" + "\n".join(numeros(r["v"], r["antes"], r["despues"])) + \
        "\nPara deshacerlo, escribe *anular*."


def simular_chat(tel: str, plan: obras.Plan, d: dict) -> str:
    v = datos.ver(plan)
    try:
        f = _fila(v, tel, _aviso("nuevo", d), None)
    except Duda as e:
        return f"Falta un dato: {e}"
    if not f:
        return "Eso no cambia la estimación."
    s = estimacion.comparar(v, f)
    if isinstance(s, str):
        return s
    e = estimacion.estimar(v)
    t = f"Simulación, no se anotó nada. {v.corto}: {frase(f, v)}."
    if s.evaluacion:
        t += (f"\n{estimacion.CIRCULO[s.evaluacion.nivel]} {s.evaluacion.titulo}. {s.evaluacion.detalle}"
              f"\nGanancia: hoy {estimacion.gana(e.dinero.utilidad)}, quedaría en {estimacion.gana(s.utilidad)}")
    return t + f"\nTérmino: hoy {estimacion.fecha(s.antes)}, quedaría en {estimacion.fecha(s.despues)}"
