"""El contrato de cada obra y sus cambios. La última versión es la vigente.

Cada versión guarda todas las condiciones. Precio, porcentajes y término se copian al plan y a la
ficha de la obra, que es de donde calcula el resto del panel. Lo demás queda escrito para consultarlo.
"""
import json
import re
from datetime import date, timedelta

from fastapi import HTTPException
from pydantic import ValidationError

from .. import db, obras
from . import base, datos
from . import modelos as m

# clave: (nombre, cómo se usa)
CAMPOS = {
    "precio_m2": ("Precio por m²", "cobro"), "devolucion_pct": ("Anticipo", "cobro"),
    "retencion_pct": ("Retención", "cobro"), "termino": ("Termina", "plazo"),
    "pago": ("Cuándo pagan", "consulta"), "multa": ("Multa por atraso", "plazo"),
    "vanos": ("Puertas y ventanas", "consulta"), "materiales": ("Materiales", "consulta"),
}
SIN_DATO = "Sin anotar"
# Ficticias. De la más antigua a la vigente: días desde el inicio, motivo y lo que valía antes del cambio siguiente.
TEXTOS = {
    "boldos": {"pago": "A 30 días de la factura", "multa": 1,
               "vanos": "No se descuentan", "materiales": "La cerámica la pone la constructora. Adhesivo y fragüe, tú."},
    "aromos": {"pago": "A 30 días de la factura", "multa": 2,
               "vanos": "Se descuentan los de más de 1 m²", "materiales": "Todo lo pone la constructora."},
    "central": {"pago": "A 45 días de la factura", "multa": 0,
                "vanos": "No se descuentan", "materiales": "La cerámica la pone la constructora. Adhesivo y fragüe, tú."},
}
CAMBIOS = {
    "boldos": [(5, "La constructora aceptó pagar antes", {"pago": "A 45 días de la factura"}),
               (9, "El piso 3 se entregó cinco días tarde", {"termino": -5})],
    "central": [(-3, "Cambiaron la cerámica por una más grande", {"precio_m2": 7500})],
}


def fecha(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} de {base.MESES[d.month - 1]} de {d.year}"


def _dicho(campo: str, valor) -> str:
    if valor in (None, ""):
        return SIN_DATO
    if campo == "precio_m2":
        return base.pesos(valor)
    if campo == "termino":
        return fecha(valor)
    if campo == "multa":
        return f"{base.numero(valor)} por mil del contrato por día de atraso" if valor else "No tiene"
    return f"{valor}%" if campo.endswith("_pct") else valor


def _actual(plan: obras.Plan, ficha, textos: dict) -> dict:
    return {c: textos.get(c, "") for c in CAMPOS} | {
        "precio_m2": plan.precio_m2, "devolucion_pct": plan.devolucion_pct,
        "retencion_pct": plan.retencion_pct, "termino": ficha["termino"]}


def _guardar(con, obra, numero, cuando, motivo, condiciones):
    con.execute("INSERT INTO contratos VALUES (?, ?, ?, ?, ?)",
                (obra, numero, cuando, motivo, json.dumps(condiciones, ensure_ascii=False)))


def _filas(con, plan, ficha) -> list[dict]:
    filas = [{**f, "condiciones": json.loads(f["condiciones"])} for f in con.execute(
        "SELECT * FROM contratos WHERE obra=? ORDER BY numero", (plan.codigo,))]
    for f in filas:  # antes la multa se guardaba escrita: «1 por mil del contrato…»
        if f["condiciones"]["multa"] and isinstance(f["condiciones"]["multa"], str):
            n = re.search(r"([0-9]+(?:[.,][0-9]+)?) por mil", f["condiciones"]["multa"])
            f["condiciones"]["multa"] = float(n[1].replace(",", ".")) if n else 0
    # Una obra cargada sin contrato guardado muestra las condiciones con que se importó
    return filas or [{"numero": 1, "fecha": ficha["inicio"], "motivo": "", "condiciones": _actual(plan, ficha, {})}]


def contrato(v) -> m.Contrato:
    with db.conexion() as con:
        filas = _filas(con, v.plan, v.ficha)
    area, versiones = sum(x.area for x in v.lotes.values()), []
    for i, f in enumerate(filas):
        c, previa = f["condiciones"], filas[i - 1]["condiciones"] if i else f["condiciones"]
        versiones.append(m.VersionContrato(
            numero=f["numero"], nombre=f"Cambio {i}" if i else "Contrato original", fecha=f["fecha"],
            motivo=f["motivo"], vigente=i == len(filas) - 1, total=(area * c["precio_m2"] + 50) // 100,
            condiciones=[m.Condicion(
                campo=k, nombre=nombre, uso=uso, valor=_dicho(k, c[k]), dato=str(c[k]),
                antes=_dicho(k, previa[k]) if previa[k] != c[k] else None) for k, (nombre, uso) in CAMPOS.items()]))
    return m.Contrato(m2=area / 100, departamentos=len(v.lotes), versiones=versiones)


def _aplicar(con, v, condiciones: dict):
    """Deja el plan y la ficha iguales a la versión vigente. Los cobros ya hechos no se tocan."""
    nuevo = v.plan.model_dump(mode="json") | {
        k: condiciones[k] for k in ("precio_m2", "devolucion_pct", "retencion_pct")}
    try:
        plan = obras.Plan.model_validate(nuevo)
    except ValidationError:
        raise HTTPException(422, "Ese valor no sirve. El anticipo y la retención no pueden sumar más de 100%.")
    con.execute("UPDATE obras SET plan=? WHERE obra=?", (plan.model_dump_json(), v.codigo))
    con.execute("UPDATE ficha_obra SET termino=? WHERE obra=?", (condiciones["termino"], v.codigo))


def _leer(v, campo: str, texto: str):
    texto = texto.strip()
    if CAMPOS[campo][1] == "cobro":
        limpio = re.sub(r"[$\s%]", "", texto)
        if not re.fullmatch(r"[0-9]{1,8}|[0-9]{1,3}(\.[0-9]{3})+", limpio):
            raise HTTPException(422, "Escribe solo el número, sin decimales.")
        limpio = limpio.replace(".", "")
        if campo == "precio_m2" and not 0 < int(limpio) <= 10_000_000:
            raise HTTPException(422, "Revisa el precio por m².")
        return int(limpio)
    if campo == "multa":
        try:
            multa = float(texto.replace(",", "."))
        except ValueError:
            raise HTTPException(422, "Escribe solo el número. Si no hay multa, escribe 0.")
        if not 0 <= multa <= 100:
            raise HTTPException(422, "Revisa la multa. Va en por mil del contrato por cada día.")
        return multa
    if campo == "termino":
        try:
            termino = date.fromisoformat(texto)
        except ValueError:
            raise HTTPException(422, "Elige la fecha de término.")
        if termino <= v.inicio:
            raise HTTPException(422, "El término tiene que ser después del inicio de la obra.")
        return termino.isoformat()
    return texto


def _sin_cobro_abierto(v, antes: dict, despues: dict):
    if v.cobro and any(antes[k] != despues[k] for k, (_, uso) in CAMPOS.items() if uso == "cobro"):
        raise HTTPException(409, f"El cobro del {v.plan.corte} ya está preparado con las condiciones de antes. "
                                 "No se puede cambiar el precio ni los descuentos.")


def cambiar(tel: str, codigo: str, d: m.CambioEntrada) -> m.Hecho:
    v = datos.mi_obra(tel, codigo)
    valor = _leer(v, d.campo, d.valor)
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        filas = _filas(con, v.plan, v.ficha)
        antes = filas[-1]["condiciones"]
        if valor == antes[d.campo]:
            raise HTTPException(409, "Esa condición ya tiene ese valor.")
        despues = antes | {d.campo: valor}
        _sin_cobro_abierto(v, antes, despues)
        if not con.execute("SELECT 1 FROM contratos WHERE obra=?", (codigo,)).fetchone():
            _guardar(con, codigo, 1, filas[0]["fecha"], "", antes)
        _aplicar(con, v, despues)
        _guardar(con, codigo, filas[-1]["numero"] + 1, base.hoy().isoformat(), d.motivo.strip(), despues)
    return m.Hecho(mensaje=f"Cambio {len(filas)} guardado. {CAMPOS[d.campo][0]}: {_dicho(d.campo, valor)}.")


def deshacer(tel: str, codigo: str, numero: int) -> m.Hecho:
    """Solo el último cambio, y nunca el contrato original."""
    v = datos.mi_obra(tel, codigo)
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        filas = _filas(con, v.plan, v.ficha)
        if len(filas) < 2 or filas[-1]["numero"] != numero:
            raise HTTPException(409, "Ese cambio ya no se puede deshacer.")
        _sin_cobro_abierto(v, filas[-1]["condiciones"], filas[-2]["condiciones"])
        con.execute("DELETE FROM contratos WHERE obra=? AND numero=?", (codigo, numero))
        _aplicar(con, v, filas[-2]["condiciones"])
    return m.Hecho(mensaje="Se quitó el último cambio del contrato.")


def sembrar_demo():
    """Contratos ficticios de las tres obras de ejemplo. Si la obra ya tiene el suyo, no lo toca."""
    with db.conexion() as con:
        for codigo, textos in TEXTOS.items():
            fila = con.execute("SELECT plan, ficha_obra.* FROM obras JOIN ficha_obra USING (obra) WHERE obra=?",
                               (codigo,)).fetchone()
            if not fila or con.execute("SELECT 1 FROM contratos WHERE obra=?", (codigo,)).fetchone():
                continue
            inicio = date.fromisoformat(fila["inicio"])
            # Se parte de lo vigente y se retrocede: así la última versión siempre calza con los cálculos
            va, pasos = _actual(obras.Plan.model_validate_json(fila["plan"]), fila, textos), []
            for dias, motivo, antes in reversed(CAMBIOS.get(codigo, [])):
                pasos.append((dias, motivo, va))
                if "termino" in antes:
                    antes = antes | {"termino": (date.fromisoformat(va["termino"])
                                                 + timedelta(antes["termino"])).isoformat()}
                va = va | antes
            for n, (dias, motivo, condiciones) in enumerate([(-10, "", va), *reversed(pasos)], 1):
                _guardar(con, codigo, n, (inicio + timedelta(dias)).isoformat(), motivo, condiciones)
