"""Un solo chat de WhatsApp, separado por obra. Solo para el dueño: un maestro trabaja en una obra.

La obra elegida decide de qué hablan sus preguntas. Los avisos llegan siempre, de cualquier obra.
"""
import re

from fastapi import HTTPException

from .. import db, obras
from . import base, consultas, datos, estimacion, imprevistos, recomendar
from .base import pesos

COLORES = "🟦🟧🟩🟪🟨🟫⬛"
MENU = {"obras", "mis obras", "menu", "cambiar obra", "cambiar de obra", "hola", "buenas", "buenos dias", "buenas tardes", "buenas noches"}
CONVIENE = re.compile(r"(que (me )?conviene( hacer)?|que (hago|puedo hacer|me recomiendas)|optimizar?|recomendacion(es)?)")
TODAS = re.compile(r"\b(todas|total|cada obra|mis obras|las obras|otras obras)\b")


def color(codigo: str) -> str:
    """El mismo siempre: depende del orden en que se cargaron las obras de ese dueño."""
    with db.conexion() as con:
        n = con.execute("""SELECT count(*) FROM obras o JOIN equipo e USING (obra) WHERE e.rol='responsable'
                           AND e.telefono=(SELECT json_extract(plan, '$.responsable') FROM obras WHERE obra=:o)
                           AND o.rowid<(SELECT rowid FROM obras WHERE obra=:o)""", {"o": codigo}).fetchone()[0]
    return COLORES[n % len(COLORES)]


def titulo(v) -> str:
    return f"{color(v.codigo)} *{v.corto.upper()}*"


def con_titulo(plan: obras.Plan, texto: str) -> str:
    v = datos.ver(plan)
    return f"{titulo(v)}\n{texto}" if v else texto


# --- En qué obra está -----------------------------------------------------
def activa(tel: str) -> str | None:
    with db.conexion() as con:
        f = con.execute("SELECT obra FROM chat_obra WHERE telefono=?", (tel,)).fetchone()
    return f[0] if f else None


def _elegir(tel: str, codigo: str | None):
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO chat_obra VALUES (?, ?)", (tel, codigo))


def nombradas(vistas: list, texto: str) -> list:
    t = consultas.limpio(texto)
    return [v for v in vistas if re.search(rf"\b({re.escape(v.codigo)}|{re.escape(consultas.limpio(v.corto))})\b", t)]


def foco(tel: str, vistas: list, texto: str, cita: str | None = None) -> list:
    """De qué obras es la pregunta: las que nombra, la del aviso que respondió, o la elegida."""
    if len(vistas) < 2:
        return vistas
    if suyas := nombradas(vistas, texto):
        return suyas
    if TODAS.search(consultas.limpio(texto)):
        return vistas
    return [v for v in vistas if v.codigo == (_de_cita(cita) or activa(tel))] or vistas


def recordar_mensaje(wamid: str, codigo: str):
    with db.conexion() as con:
        con.execute("INSERT OR IGNORE INTO mensaje_obra VALUES (?, ?)", (wamid, codigo))


def _de_cita(wamid: str | None) -> str | None:
    if not wamid:
        return None
    with db.conexion() as con:
        f = con.execute("SELECT obra FROM mensaje_obra WHERE mensaje=?", (wamid,)).fetchone()
    return f[0] if f else None


# --- Menú -----------------------------------------------------------------
def _resumen(v) -> str:
    """Una línea de hasta 72 letras, que es lo que deja WhatsApp."""
    e = estimacion.estimar(v)
    if not e.evaluacion:
        return f"Va en {base.numero(round(v.avance))}%"
    return (f"{estimacion.CIRCULO[e.evaluacion.nivel]} {e.evaluacion.titulo}. "
            f"{'Ganas' if e.dinero.utilidad >= 0 else 'Pierdes'} {pesos(abs(e.dinero.utilidad))}")[:72]


def menu(tel: str) -> dict:
    vistas = sorted(datos.mis_obras(tel), key=lambda v: COLORES.index(color(v.codigo)))
    filas = [(f"obra:{v.codigo}", f"{color(v.codigo)} {v.corto}"[:24], _resumen(v)) for v in vistas[:9]]
    if len(vistas) > 1:
        filas = [*filas[:8], ("obra:", "Todas mis obras", "Cómo van todas juntas"),
                 ("conviene", "💡 ¿Qué me conviene?", "Cómo ganar más entre todas tus obras")]
    return {"texto": "¿Qué obra quieres ver?",
            "lista": filas, "boton": "Elegir obra"}


def abrir(tel: str, codigo: str) -> dict:
    vistas = datos.mis_obras(tel)
    v = next((x for x in vistas if x.codigo == codigo), None)
    if codigo and not v:
        return menu(tel)
    _elegir(tel, codigo or None)
    if not v:
        lineas = [f"{titulo(x)}\n{_resumen(x)}" for x in sorted(vistas, key=lambda x: COLORES.index(color(x.codigo)))]
        return {"texto": "*Tus obras*\n\n" + "\n\n".join(lineas) + "\n\n" + consultas._total(vistas),
                "botones": [("menu", "Elegir una obra")]}
    e, partes = estimacion.estimar(v), [titulo(v)]
    numeros = [f"Avance: *{base.numero(round(v.avance))}%*, a esta fecha debería ir en {base.numero(round(v.esperado))}%"]
    if e.evaluacion:
        x = e.evaluacion
        partes[0] += f"\n{estimacion.CIRCULO[x.nivel]} *{x.titulo}*"
        partes.append(" ".join(y for y in (x.detalle, estimacion.negocio(v, e.dinero.utilidad)) if y))
        numeros.append(f"Ganancia: al partir {estimacion.gana(e.dinero.plan)}, hoy *{estimacion.gana(e.dinero.utilidad)}*")
    if e.termino:
        numeros.append(f"Término: contrato {estimacion.fecha(v.termino)}, hoy *{estimacion.fecha(e.termino)}*")
    partes.append("*En números*\n" + "\n".join([*numeros, f"Listo para cobrar: *{pesos(v.listo)}*"]))
    if pendientes := [t for t in datos.tareas(tel, [v]) if t.tipo not in ("atraso", "gasto")][:3]:
        partes.append("*Por resolver*\n" + "\n".join(f"- {t.titulo}" for t in pendientes))
    return {"texto": "\n\n".join(partes), "botones": [("menu", "Cambiar de obra")] if len(vistas) > 1 else []}


def _es_dueno(tel: str) -> bool:
    return bool(obras.asignaciones(tel, "responsable"))


def comando(tel: str, texto: str) -> dict | None:
    """«obras», «hola» o el nombre de una obra, a secas."""
    t = consultas.limpio(texto).strip(" .!¡¿?")
    if len(t) > 60 or not _es_dueno(tel):
        return None
    vistas = datos.mis_obras(tel)
    if not vistas:
        return None
    if t in MENU:
        return menu(tel)
    if CONVIENE.fullmatch(t):
        return recomendar.mensaje(tel)
    if t in ("todas", "todas mis obras"):
        return abrir(tel, "")
    v = next((v for v in vistas if t in (v.codigo, consultas.limpio(v.corto), consultas.limpio(v.nombre))), None)
    return abrir(tel, v.codigo) if v else None


def toco(tel: str, id_: str) -> dict | None:
    """Un botón o una fila de la lista. El permiso se revisa de nuevo: el id viene de afuera."""
    if not _es_dueno(tel):
        return None
    if id_ == "menu":
        return menu(tel)
    if id_.startswith("obra:"):
        return abrir(tel, id_[5:])
    if re.fullmatch(r"anular:\d{1,9}", id_):
        return {"texto": imprevistos.anular(tel, int(id_[7:])) or "Ese cambio ya no se puede anular."}
    if id_ == "conviene":
        return recomendar.mensaje(tel)
    if re.fullmatch(r"hacer:\d{1,9}", id_):
        try:
            r = recomendar.aplicar(tel, int(id_[6:]))
        except HTTPException as e:
            return {"texto": e.detail, "botones": [("conviene", "¿Qué me conviene?")]}
        return {"texto": r["texto"], "botones": [(f"avisar:{r['deshacer']}", "Avisarle al equipo"),
                                                 (f"anular:{r['deshacer']}", "Anular")] if r["deshacer"] else []}
    return None


async def avisar(tel: str, id_: str) -> dict | None:
    if not _es_dueno(tel) or not re.fullmatch(r"avisar:\d{1,9}", id_):
        return None
    return {"texto": await recomendar.avisar_equipo(tel, int(id_[7:]))}


def opciones_aviso(plan: obras.Plan, deshacer: int | None, propuesta: int | None = None) -> list[tuple[str, str]]:
    return ([(f"hacer:{propuesta}", "Hacer ese cambio")] if propuesta else []) + [(f"obra:{plan.codigo}", "Ver obra")] + ([(f"anular:{deshacer}", "Anular")] if deshacer else [])
