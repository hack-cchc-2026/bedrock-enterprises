"""Bitácora de un corte por obra. Áreas enteras en centésimas de m² y dinero en CLP."""
import json
import re
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import db

Telefono = Annotated[str, Field(pattern=r"^[0-9]{7,15}$")]
Lote = Annotated[str, Field(pattern=r"^[0-9]{1,6}$")]
Area = Annotated[Decimal, Field(gt=0, decimal_places=2, max_digits=10)]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,29}$")
    nombre: str = Field(min_length=1, max_length=80)
    corte: str = Field(min_length=1, max_length=40)
    responsable: Telefono
    maestros: set[Telefono] = Field(min_length=1)
    precio_m2: int = Field(gt=0, strict=True)
    devolucion_pct: int = Field(ge=0, le=100, strict=True)
    retencion_pct: int = Field(ge=0, le=100, strict=True)
    saldo_anticipo: int = Field(ge=0, strict=True)
    superficies: dict[Lote, Area] = Field(min_length=1)
    anteriores: set[Lote]
    respaldados: set[Lote]

    @model_validator(mode="after")
    def validar(self):
        if self.devolucion_pct + self.retencion_pct > 100:
            raise ValueError("Descuentos superiores al bruto")
        if self.anteriores & self.respaldados or not (
            self.anteriores | self.respaldados
        ) <= self.superficies.keys():
            raise ValueError("Lotes duplicados o ajenos al contrato")
        return self


class Avance(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    departamento: Lote
    porcentaje_acumulado: int = Field(ge=0, le=100)


class Aviso(BaseModel):
    """Algo que cambia la estimación. Es una propuesta de la IA: panel/imprevistos.py la revisa."""
    model_config = ConfigDict(extra="forbid", strict=True)
    accion: Literal["nuevo", "cerrar"] = Field(description="cerrar: se resolvió, llegó, volvió o ya se puede trabajar")
    tipo: Literal["falta", "renuncia", "cancha", "material", "parada", "rehacer"]
    persona: str = Field("", max_length=80, description="Solo en falta y renuncia. yo, si habla de sí mismo")
    departamentos: list[Lote] = Field([], max_length=200, description="En cancha y rehacer")
    desde: str | None = Field(None, description="AAAA-MM-DD, primer día afectado. null es hoy")
    hasta: str | None = Field(None, description="AAAA-MM-DD, último día afectado. «Hasta el miércoles» es el miércoles. "
                              "«Lo entregan el miércoles» o «el miércoles se puede entrar» es el martes")
    sin_fecha: bool = Field(False, description="true si dice que no sabe hasta cuándo")
    m2: float | None = Field(None, gt=0, description="Solo en rehacer, si lo dice")
    detiene: Literal["si", "no", "no_se"] = Field("no_se", description="En material: si están parados por eso")
    motivo: str = Field("", max_length=200, description="Por qué, con sus palabras y corto")


class Lectura(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    estado: Literal["claro", "revisar", "otro"]
    avances: list[Avance] = Field(max_length=40)
    incidencia: str = Field(max_length=300)
    corrige: bool = Field(False, description="true solo si dice que se equivocó en algo que él ya había informado")
    imprevistos: list[Aviso] = Field([], max_length=6)


def importar(plan: Plan):
    """Alta única. Nunca sobrescribir un histórico al volver a importar."""
    with db.conexion() as con:
        con.execute("INSERT INTO obras VALUES (?, ?)", (plan.codigo, plan.model_dump_json()))
        con.executemany(
            "INSERT INTO equipo VALUES (?, ?, ?)",
            [(plan.codigo, t, "maestro") for t in plan.maestros]
            + [(plan.codigo, plan.responsable, "responsable")],
        )
        for lote, m2 in plan.superficies.items():
            previo = lote in plan.anteriores
            validado = lote in plan.respaldados
            con.execute(
                "INSERT INTO lotes VALUES (?, ?, ?, ?, ?, ?, NULL)",
                (plan.codigo, lote, int(m2 * 100), 100 if previo or validado else 0,
                 previo, "Carga inicial" if validado else None),
            )


def _obra_de_hoy(con, telefono: str) -> str | None:
    """Si el dueño lo movió unos días, sus mensajes son de la obra donde está trabajando."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name='imprevistos'").fetchone():
        return None  # piloto sin panel
    from .panel import base
    f = con.execute("""SELECT obra FROM imprevistos WHERE persona=:t AND tipo='refuerzo' AND grupo IS NOT NULL
                       AND desde<=:h AND hasta>=:h ORDER BY id DESC""", {"t": telefono, "h": base.hoy().isoformat()}).fetchone()
    return f[0] if f else None


def asignaciones(telefono: str, rol: str) -> list[Plan]:
    with db.conexion() as con:
        if rol == "maestro" and (hoy := _obra_de_hoy(con, telefono)):
            return [Plan.model_validate_json(con.execute("SELECT plan FROM obras WHERE obra=?", (hoy,)).fetchone()[0])]
        return [Plan.model_validate_json(f[0]) for f in con.execute(
            """SELECT plan FROM obras JOIN equipo USING (obra)
               WHERE telefono=? AND rol=? ORDER BY obra""", (telefono, rol)
        )]


def recibir(con, msg_id, telefono, texto):
    """Vincular solo a una obra asignada. Mantener el resto para revisión local."""
    codigos = [r[0] for r in con.execute(
        "SELECT obra FROM equipo WHERE telefono=? AND rol='maestro'", (telefono,)
    )]
    if not codigos:
        return
    if hoy := _obra_de_hoy(con, telefono):
        codigos = [hoy]
    # «muro norte» o «el 202» no son identificadores de obra.
    menciones = set(re.findall(
        r"(?:^([a-z][a-z0-9_-]*)\s*[:,]|\bobra\s+([a-z][a-z0-9_-]*))", texto.lower()
    ))
    if len(codigos) > 1:
        referencias = {prefijo or nombre for prefijo, nombre in menciones}
        codigos = list(referencias) if referencias <= set(codigos) else []
    obra = codigos[0] if len(codigos) == 1 else None
    con.execute(
        """INSERT INTO reportes (mensaje, telefono, recibido, original, obra, motivo)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (msg_id, telefono, datetime.now(timezone.utc).isoformat(), texto, obra,
         "Obra ambigua" if not obra else "Pendiente de interpretación"),
    )


def pendiente(msg_id, codigo=None):
    """Recuperación manual solo para obras autorizadas y reportes sin procesar."""
    with db.conexion() as con:
        if codigo:
            con.execute(
                """UPDATE reportes SET obra=?, motivo='Pendiente de interpretación'
                   WHERE mensaje=? AND obra IS NULL AND EXISTS (
                       SELECT 1 FROM equipo WHERE obra=? AND rol='maestro'
                       AND equipo.telefono=reportes.telefono)""", (codigo, msg_id, codigo)
            )
        fila = con.execute(
            """SELECT telefono, original, plan FROM reportes LEFT JOIN obras USING (obra)
               WHERE mensaje=? AND lectura IS NULL""", (msg_id,)
        ).fetchone()
        if not fila:
            return None
        plan = Plan.model_validate_json(fila["plan"]) if fila["plan"] else None
        if codigo and (not plan or plan.codigo != codigo):
            raise ValueError("Asignación no permitida")
        return fila["telefono"], fila["original"], plan


SIN_LEER = "Falló la interpretación"


def sin_leer() -> list[str]:
    """Mensajes guardados que la IA no alcanzó a leer, por ejemplo por falta de saldo o de conexión."""
    with db.conexion() as con:
        return [f[0] for f in con.execute("""SELECT mensaje FROM reportes WHERE motivo=? AND lectura IS NULL AND obra IS NOT NULL
                                             AND recibido>=? ORDER BY rowid LIMIT 5""",
                                          (SIN_LEER, (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()))]


CORRECCION = re.compile(r"\b(corrijo|correcci[oó]n|me equivoqu[eé]|nos equivocamos)\b", re.I)


def ultimo_reporte(con, obra: str, telefono: str) -> dict | None:
    """Lo último que anotó esta persona en la obra: {original, lotes: {lote: (antes, quedó)}}."""
    f = con.execute("""SELECT rowid, original, lectura, incremento FROM reportes WHERE obra=? AND telefono=? AND motivo=''
                       AND json_array_length(lectura, '$.avances')>0 AND recibido>=datetime('now', '-2 days')
                       ORDER BY rowid DESC LIMIT 1""", (obra, telefono)).fetchone()
    if not f:
        return None
    lotes = {}
    for a in Lectura.model_validate_json(f["lectura"]).avances:
        previo = con.execute("""SELECT json_extract(a.value, '$.porcentaje_acumulado') FROM reportes, json_each(lectura, '$.avances') a
                                WHERE obra=? AND motivo='' AND reportes.rowid<? AND json_extract(a.value, '$.departamento')=?
                                ORDER BY reportes.rowid DESC LIMIT 1""", (obra, f["rowid"], a.departamento)).fetchone()
        lotes[a.departamento] = (previo[0] if previo else 0, a.porcentaje_acumulado)
    return {"original": f["original"], "lotes": lotes}


def _puede_corregir(con, fila, lote, corrige):
    """El maestro solo baja lo último que él mismo informó, y solo si nadie revisó el respaldo."""
    if not corrige:
        return False
    ultimo = con.execute(
        """SELECT telefono FROM reportes, json_each(lectura, '$.avances') a
           WHERE obra=? AND motivo='' AND json_extract(a.value, '$.departamento')=?
           ORDER BY reportes.rowid DESC LIMIT 1""", (fila["obra"], lote)
    ).fetchone()
    return bool(ultimo) and ultimo["telefono"] == fila["telefono"]


def _revisar(con, fila, lectura, antes=""):
    """`antes` es lo que ya había dicho, si este mensaje responde una pregunta."""
    dicho = f"{antes} {fila['original']}"
    corrige = lectura.corrige or bool(CORRECCION.search(dicho))
    if corrige and (ultimo := ultimo_reporte(con, fila["obra"], fila["telefono"])):
        dicho += " " + ultimo["original"]  # «me equivoqué, era el 203» habla del 202 que dijo antes
    if lectura.estado == "otro":
        return "Fuera de alcance"
    if lectura.estado != "claro" or not (
            lectura.avances or lectura.incidencia.strip() or lectura.imprevistos):
        return "Información incompleta"
    vistos = set()
    for item in lectura.avances:
        lote = item.departamento
        if lote in vistos:
            return "Departamento repetido en el mensaje"
        vistos.add(lote)
        if not re.search(rf"(?<!\w){lote}(?!\w)", dicho):
            return "Departamento sin referencia explícita"
        actual = con.execute(
            "SELECT * FROM lotes WHERE obra=? AND lote=?", (fila["obra"], lote)
        ).fetchone()
        if not actual:
            return "Departamento fuera del contrato"
        if actual["anterior"]:
            return f"{lote} ya reconocido en un corte anterior"
        if item.porcentaje_acumulado < actual["porcentaje"] and (
            actual["respaldo"] or not _puede_corregir(con, fila, lote, corrige)
        ):
            return f"Retroceso en {lote}. Verificar antes de corregir"
    return ""


def _instalado(area, porcentaje):
    return (area * porcentaje + 50) // 100


def objecion(msg_id: str, lectura: Lectura, antes="") -> str:
    """Por qué no se podría anotar, sin cambiar nada."""
    with db.conexion() as con:
        fila = con.execute("SELECT * FROM reportes WHERE mensaje=?", (msg_id,)).fetchone()
        return _revisar(con, fila, lectura, antes)


def aplicar(msg_id: str, lectura: Lectura | None, antes="") -> str:
    """Revisar el lote completo antes de mutar. Un reenvío usa porcentajes absolutos."""
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        fila = con.execute("SELECT * FROM reportes WHERE mensaje=?", (msg_id,)).fetchone()
        if not fila or not fila["obra"] or fila["lectura"] is not None:
            raise ValueError("Reporte sin obra o ya procesado")
        motivo = _revisar(con, fila, lectura, antes) if lectura else SIN_LEER
        incremento = 0
        if not motivo:
            for item in lectura.avances:
                area, previo = con.execute(
                    "SELECT area, porcentaje FROM lotes WHERE obra=? AND lote=?",
                    (fila["obra"], item.departamento),
                ).fetchone()
                incremento += _instalado(area, item.porcentaje_acumulado) - _instalado(area, previo)
                con.execute(
                    "UPDATE lotes SET porcentaje=? WHERE obra=? AND lote=?",
                    (item.porcentaje_acumulado, fila["obra"], item.departamento),
                )
        con.execute(
            "UPDATE reportes SET lectura=?, motivo=?, incremento=? WHERE mensaje=?",
            (lectura.model_dump_json() if lectura else None, motivo, incremento, msg_id),
        )
        return motivo


def validar(plan: Plan, lote: str, referencia: str) -> bool:
    """Constancia de revisión humana, sin inferir calidad desde una foto."""
    if not referencia.strip():
        return False
    with db.conexion() as con:
        return con.execute(
            """UPDATE lotes SET respaldo=?, revisado_en=? WHERE obra=? AND lote=?
               AND anterior=0 AND porcentaje=100 AND respaldo IS NULL""",
            (referencia, datetime.now(timezone.utc).isoformat(), plan.codigo, lote),
        ).rowcount == 1


def resumen(plan: Plan) -> dict:
    with db.conexion() as con:
        con.execute("BEGIN")
        lotes = con.execute(
            "SELECT * FROM lotes WHERE obra=? ORDER BY lote", (plan.codigo,)
        ).fetchall()
        reportes = con.execute(
            """SELECT recibido, original, motivo, lectura, incremento / 100.0 AS incremento_m2 FROM reportes
               WHERE obra=? AND motivo!='Fuera de alcance' ORDER BY rowid DESC LIMIT 20""",
            (plan.codigo,),
        ).fetchall()

    instalado = anterior = listo = 0
    detalle = []
    for fila in lotes:
        area = fila["area"]
        avance = _instalado(area, fila["porcentaje"])
        instalado += avance
        if fila["anterior"]:
            anterior += area
            estado = "anterior"
        elif fila["respaldo"]:
            listo += area
            estado = "listo"
        elif fila["porcentaje"] == 100:
            estado = "sin respaldo"
        elif fila["porcentaje"]:
            estado = "parcial"
        else:
            estado = "pendiente"
        detalle.append(dict(departamento=fila["lote"], estado=estado, m2=area / 100,
                            instalado_m2=avance / 100, porcentaje=fila["porcentaje"],
                            respaldo=fila["respaldo"], revisado_en=fila["revisado_en"]))

    bruto = (listo * plan.precio_m2 + 50) // 100
    devolucion = min(plan.saldo_anticipo, (bruto * plan.devolucion_pct + 50) // 100)
    retencion = min(bruto - devolucion, (bruto * plan.retencion_pct + 50) // 100)
    return dict(
        obra=plan.nombre, corte=plan.corte, instalado_m2=instalado / 100,
        anterior_m2=anterior / 100, presentable_m2=listo / 100,
        bruto=bruto, devolucion=devolucion, retencion=retencion,
        neto_estimado=bruto - devolucion - retencion, lotes=detalle,
        bitacora=[{**r, "lectura": json.loads(r["lectura"]) if r["lectura"] else None}
                  for r in reportes],
    )
