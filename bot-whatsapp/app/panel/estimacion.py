"""Junta los datos de una obra, se los pasa al motor y los deja listos para el panel y WhatsApp."""
import json
from dataclasses import asdict
from datetime import date, timedelta

from fastapi import HTTPException

from .. import db, evaluacion, motor
from . import base, contrato, datos
from . import modelos as m
from .base import pesos

CIRCULO = {"rojo": "🔴", "amarillo": "🟡", "verde": "🟢"}
TITULO = {"falta": "Faltó {quien}", "renuncia": "{quien} ya no sigue", "refuerzo": "Entró {quien}",
          "cancha": "Sin cancha: {zona}", "material": "Faltó material", "parada": "Obra detenida",
          "rehacer": "Rehacer {m2} m²"}
# Costos ficticios de la demo. En dos obras los ceramistas van a trato, por m²; en la otra, todos por día
PAGO_DEMO = {"Maestro ceramista": 42000, "Ceramista": 38000, "Ayudante": 26000, "Bodega y compras": 9000}
TRATO_DEMO = {"boldos": 3500, "aromos": 3700}
# gasto diario y materiales por m²
OBRA_DEMO = {"boldos": (8000, 900), "aromos": (8000, 0), "central": (6000, 900)}
# tipo, desde y hasta en días desde el inicio, motivo
IMPREVISTOS_DEMO = {"boldos": ("material", 6, 7, "No llegó el adhesivo"),
                    "aromos": ("parada", 9, 12, "La constructora cerró la torre por un corte de agua")}


def _parametros(con, codigo) -> dict:
    f = con.execute("SELECT * FROM parametros_obra WHERE obra=?", (codigo,)).fetchone()
    return dict(f) if f else {"sabado": 0, "feriados": 1, "gasto_dia": None, "material_m2": None}


def cargar(v, extra: dict | None = None):
    """(obra para el motor, filas de imprevistos, personas, parámetros, avisos)."""
    with db.conexion() as con:
        p = _parametros(con, v.codigo)
        gente = [dict(f) for f in con.execute(
            """SELECT e.telefono, pe.nombre, r.m2_dia, r.costo, r.pago FROM equipo e
               LEFT JOIN personas pe USING (telefono)
               LEFT JOIN rendimientos r ON r.obra=e.obra AND r.telefono=e.telefono
               WHERE e.obra=? AND e.rol='maestro'""", (v.codigo,))]
        filas = [{**f, "lotes": json.loads(f["lotes"])} for f in con.execute(
            "SELECT * FROM imprevistos WHERE obra=? ORDER BY desde DESC, id DESC", (v.codigo,))]
        frentes = {f["lote"]: dict(f) for f in con.execute(
            "SELECT * FROM frentes WHERE obra=? AND bloqueado=1", (v.codigo,))}
    if extra:
        filas.insert(0, {"id": 0, **extra})
    # Un departamento bloqueado en el edificio es una zona sin cancha que sigue abierta
    filas += [{"id": f"f{x.lote}", "tipo": "cancha", "persona": None, "nombre": "", "lotes": [x.lote], "hasta": None,
               "desde": base.local(frentes[x.lote]["desde"]).date().isoformat(), "m2": None, "costo": None,
               "motivo": x.motivo or "", "quien": None} for x in v.lotes.values() if x.estado == "bloqueado" and x.lote in frentes]
    con_avance = {}
    for r in datos.reportes(v.codigo):
        d = base.local(r["recibido"]).date()
        con_avance[d] = con_avance.get(d, 0) + (r["incremento"] or 0)
    ingreso, avisos, gastado = (round(v.area * v.plan.precio_m2) + 50) // 100, [], 0
    for b in datos.boletas(v.plan.responsable):
        if b["obra"] == v.codigo and not b["repetida_de"]:
            monto = b["monto_total"] or 0
            if monto > ingreso:
                avisos.append(f"No contamos una boleta de {pesos(monto)}: es más que todo el contrato. Revísala en Gastos.")
            else:
                gastado += monto
    vigente = contrato.contrato(v).versiones[-1]
    multa = float(next(c.dato for c in vigente.condiciones if c.campo == "multa") or 0)
    o = motor.Obra(
        inicio=v.inicio, termino=v.termino, hoy=base.hoy(), hecho=v.resumen["instalado_m2"], ingreso=ingreso,
        quedan={x.lote: x.m2 * (100 - x.pct) / 100 for x in v.lotes.values() if x.pct < 100},
        personas=tuple(motor.Persona(g["telefono"], g["m2_dia"] or 0, g["costo"] or 0, g["pago"] or "dia") for g in gente),
        imprevistos=tuple(motor.Imprevisto(
            str(f["id"]), f["tipo"], date.fromisoformat(f["desde"]), date.fromisoformat(f["hasta"]) if f["hasta"] else None,
            f["persona"], frozenset(f["lotes"]), f["m2"] or 0, f["costo"] or 0, f.get("pago") or "dia") for f in filas),
        con_avance=frozenset(d for d, x in con_avance.items() if x > 0), sabado=bool(p["sabado"]),
        feriados=bool(p["feriados"]), gasto_dia=p["gasto_dia"] or 0, material_m2=p["material_m2"] or 0,
        multa_mil=multa, gastado=gastado)
    return o, filas, gente, p, avisos


def _sin_dato(gente, p) -> list[str]:
    faltan = [f"cuánto le pagas a {g['nombre'] or 'un maestro'}" for g in gente if g["m2_dia"] and g["costo"] is None]
    faltan += ["cuánto gastas por día"] if p["gasto_dia"] is None else []
    return faltan + (["cuánto gastas en materiales por m²"] if p["material_m2"] is None else [])


def zona_dicha(todos, lotes: list[str]) -> str:
    """«piso 3» en vez de 301, 302, 303 y 304."""
    pisos, partes = {}, []
    for x in sorted(todos):
        pisos.setdefault(x[:-2], []).append(x)
    for piso, suyos in pisos.items():
        dentro = [x for x in suyos if x in lotes]
        partes += [f"piso {piso}"] if piso and len(dentro) == len(suyos) > 1 else dentro
    return ", ".join(partes) or ", ".join(lotes)


def _titulo(f, gente, todos) -> str:
    if f.get("grupo"):  # se movió entre obras: no es que haya faltado
        return f["motivo"]
    quien = f["nombre"] or next((g["nombre"] for g in gente if g["telefono"] == f["persona"]), None) or "un maestro"
    return TITULO[f["tipo"]].format(quien=quien, zona=zona_dicha(todos, f["lotes"]), m2=base.numero(f["m2"] or 0))


def estimar(v) -> m.Estimacion:
    o, filas, gente, p, avisos = cargar(v)
    e, faltan = motor.estimar(o), _sin_dato(gente, p)
    original = {c.campo: c.dato for c in contrato.contrato(v).versiones[0].condiciones}
    plan = motor.plan(o, {x.lote: x.m2 for x in v.lotes.values()},
                      (round(v.area * int(original["precio_m2"])) + 50) // 100,
                      date.fromisoformat(original["termino"]), float(original["multa"] or 0))
    r, dinero = e.ahora, None
    if r and plan and not faltan:
        dinero = m.Dinero(
            ingreso=o.ingreso, mano_obra=r.mano_obra, gastado=o.gastado, por_gastar=r.material + r.otros, multa=r.multa,
            utilidad=r.utilidad, margen=round(r.utilidad * 100 / o.ingreso, 1), plan=plan.utilidad,
            plan_margen=round(plan.utilidad * 100 / plan_ingreso, 1) if (plan_ingreso := plan.utilidad + plan.mano_obra
                + plan.otros + plan.material + plan.multa) else 0, dia_parado=e.dia_parado)
    x = evaluacion.obra(evaluacion.Cifras(o.ingreso, r.utilidad, plan.utilidad, e.dia_parado,
                                          r.atraso if v.faltan > 0 else 0)) if dinero else None
    return m.Estimacion(
        evaluacion=m.Evaluacion(**asdict(x)) if x else None,
        termino=r.termino if r and v.faltan > 0 else None, desfase=r.atraso if r and v.faltan > 0 else None,
        dias_plan=plan.dias if plan else None, dias=r.dias if r else None,
        m2_esperado=round(e.esperado_dia, 1), m2_real=round(e.real_dia, 1) if e.real_dia else None,
        m2_usado=round(e.usado_dia, 1), dias_con_avance=len(o.con_avance), dinero=dinero, faltan=faltan, avisos=avisos,
        parametros=m.Parametros(**{k: p[k] for k in ("sabado", "feriados", "gasto_dia", "material_m2")}),
        imprevistos=[m.Imprevisto(
            id=str(f["id"]), tipo=f["tipo"], titulo=_titulo(f, gente, v.plan.superficies), motivo="" if f.get("grupo") else f["motivo"], desde=f["desde"], hasta=f["hasta"],
            dias=e.impactos.get(str(f["id"]), (None,))[0],
            plata=e.impactos[str(f["id"])][1] if dinero and str(f["id"]) in e.impactos else None,
            se_quita=not str(f["id"]).startswith("f"),
            quien=datos.nombre(f["quien"]) if f["quien"] else None) for f in filas])


# --- Lo que el dueño anota ------------------------------------------------
def _revisar(v, d: m.ImprevistoEntrada) -> dict:
    with db.conexion() as con:
        equipo = [f[0] for f in con.execute("SELECT telefono FROM equipo WHERE obra=? AND rol='maestro'", (v.codigo,))]
    persona = next((t for t in equipo if base.ficha_de(t) == d.persona), None) if d.persona else None
    if d.tipo in ("falta", "renuncia") and not persona:
        raise HTTPException(422, "Elige a quién le pasó.")
    if d.tipo == "cancha" and not (d.lotes and set(d.lotes) <= v.lotes.keys()):
        raise HTTPException(422, "Elige los departamentos que no están disponibles.")
    if d.tipo in ("rehacer", "refuerzo") and not d.m2:
        raise HTTPException(422, "Escribe cuántos m² son.")
    if d.tipo == "refuerzo" and (d.costo is None or not d.nombre.strip()):
        raise HTTPException(422, "Escribe el nombre y cuánto le pagarías por día.")
    if d.desde < v.inicio:
        raise HTTPException(422, "La fecha es anterior al inicio de la obra.")
    if (d.hasta or d.desde) < d.desde:
        raise HTTPException(422, "La fecha final tiene que ser después de la primera.")
    if (d.hasta or d.desde) > base.hoy() + timedelta(365):
        raise HTTPException(422, "Esa fecha está demasiado lejos.")
    un_dia = d.tipo == "rehacer"
    return {"tipo": d.tipo, "persona": persona if d.tipo in ("falta", "renuncia") else None,
            "nombre": d.nombre.strip() if d.tipo == "refuerzo" else "", "lotes": d.lotes if d.tipo == "cancha" else [],
            "desde": d.desde.isoformat(),
            "hasta": None if d.tipo == "renuncia" else d.desde.isoformat() if un_dia else d.hasta and d.hasta.isoformat(),
            "m2": d.m2 if d.tipo in ("rehacer", "refuerzo") else None,
            "costo": d.costo if d.tipo == "refuerzo" else None, "motivo": d.motivo.strip()}


def simular(tel: str, codigo: str, d: m.ImprevistoEntrada) -> m.Simulacion:
    """Cuánto cambia la obra si pasa esto. No guarda nada."""
    v = datos.mi_obra(tel, codigo)
    s = comparar(v, _revisar(v, d))
    if isinstance(s, str):
        raise HTTPException(409, s)
    return s


def comparar(v, fila: dict) -> m.Simulacion | str:
    o, _, gente, p, _ = cargar(v)
    antes, (con, *_) = motor.estimar(o), cargar(v, fila)
    despues = motor.estimar(con)
    if not antes.ahora or not despues.ahora:
        return "Así la obra no termina: no queda nadie que instale."
    dias, plata = despues.impactos["0"]
    con_plata = not _sin_dato(gente, p)
    hoy = cifras(estimar(v)) if con_plata else None
    x = evaluacion.cambio(hoy, evaluacion.Cifras(
        hoy.ingreso, despues.ahora.utilidad, hoy.plan, despues.dia_parado, despues.ahora.atraso)) if hoy else None
    return m.Simulacion(antes=antes.ahora.termino, despues=despues.ahora.termino, dias=dias,
                        plata=plata if con_plata else None, utilidad=despues.ahora.utilidad if con_plata else None,
                        evaluacion=m.Evaluacion(**asdict(x)) if x else None)


def anotar(tel: str, codigo: str, d: m.ImprevistoEntrada) -> m.Hecho:
    s = simular(tel, codigo, d)
    f = _revisar(datos.mi_obra(tel, codigo), d)
    with db.conexion() as con:
        con.execute("""INSERT INTO imprevistos (obra, tipo, persona, nombre, lotes, desde, hasta, m2, costo, motivo, creado_en)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (codigo, f["tipo"], f["persona"], f["nombre"], json.dumps(f["lotes"]), f["desde"], f["hasta"],
                     f["m2"], f["costo"], f["motivo"], base.utc()))
    return m.Hecho(mensaje="Anotado. " + efecto(s.dias, s.plata).capitalize() + ".")


def quitar(tel: str, codigo: str, id: int) -> m.Hecho:
    datos.mi_obra(tel, codigo)
    with db.conexion() as con:
        f = con.execute("SELECT grupo FROM imprevistos WHERE id=? AND obra=?", (id, codigo)).fetchone()
        if not f:
            raise HTTPException(404, "No encontramos ese imprevisto")
        # Mover a alguien son dos partes: si se quita una, vuelve todo
        con.execute("DELETE FROM imprevistos WHERE id=? OR (grupo IS NOT NULL AND grupo=?)", (id, f["grupo"]))
    return m.Hecho(mensaje="Se quitó y se calculó todo de nuevo.")


def ajustar(tel: str, codigo: str, d: m.Parametros) -> m.Hecho:
    datos.mi_obra(tel, codigo)
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO parametros_obra VALUES (?, ?, ?, ?, ?)",
                    (codigo, d.sabado, d.feriados, d.gasto_dia, d.material_m2))
    return m.Hecho(mensaje="Guardado. La estimación ya usa estos datos.")


# --- En palabras, para WhatsApp -------------------------------------------
def efecto(dias: int | None, plata: int | None) -> str:
    n = abs(dias or 0)
    t = "no cambia los días" if not n else f"{'suma' if dias > 0 else 'ahorra'} {n} día{'s' if n > 1 else ''} de trabajo"
    if plata:
        t += f" y {'cuesta' if plata < 0 else 'mejora la ganancia en'} {pesos(abs(plata))}"
    return t


def termino_dicho(e: m.Estimacion) -> str:
    if not e.termino:
        return ""
    d = abs(e.desfase)
    return f"terminan cerca del {e.termino.day} de {base.MESES[e.termino.month - 1]}, " + (
        f"{d} día{'s' if d > 1 else ''} {'después' if e.desfase > 0 else 'antes'} de lo que dice el contrato" if d
        else "justo en la fecha del contrato")


def n_dias(n: int) -> str:
    return f"{n} día{'' if n == 1 else 's'}"


def fecha(d: date) -> str:
    return f"{d.day} de {base.MESES[d.month - 1]}"


def cifras(e: m.Estimacion) -> evaluacion.Cifras | None:
    d = e.dinero
    return evaluacion.Cifras(d.ingreso, d.utilidad, d.plan, d.dia_parado, e.desfase or 0) if d else None


def gana(n: int) -> str:
    """La ganancia, o la pérdida dicha como pérdida."""
    return pesos(n) if n >= 0 else f"pérdida de {pesos(-n)}"


def dicho(v) -> str:
    """Para el chat del dueño: primero qué significa, después los números con su antes."""
    e = estimar(v)
    if not e.dinero:
        t = f"*{v.corto}*: " + (termino_dicho(e) or "no hay datos para estimar el término") + "."
        return t + (" Para saber cuánto gana falta anotar en el panel " + ", ".join(e.faltan) + "." if e.faltan else "")
    d, x = e.dinero, e.evaluacion
    t = (f"*{v.corto}*\n{CIRCULO[x.nivel]} {x.titulo}. {x.detalle}\n{negocio(v, d.utilidad)}".rstrip()
         + f"\nGanancia: al partir {gana(d.plan)}, hoy {gana(d.utilidad)} (sin IVA)")
    if e.termino:
        t += f"\nTérmino: contrato {fecha(v.termino)}, hoy {fecha(e.termino)}"
    if d.dia_parado and e.termino:
        t += f"\nCada día parado cuesta {pesos(d.dia_parado)}"
    for i in sorted(e.imprevistos, key=lambda i: i.plata or 0)[:4]:
        t += f"\nImprevisto: {i.titulo}{f' ({i.motivo})' if i.motivo else ''}, {efecto(i.dias, i.plata)}"
    return t


def negocio(v, utilidad: int) -> str:
    """Qué parte de lo que gana el dueño pone esta obra."""
    otras = [estimar(x).dinero for x in datos.mis_obras(v.plan.responsable) if x.codigo != v.codigo]
    return evaluacion.en_el_negocio(utilidad, [d.utilidad for d in otras if d])


# --- Demo -----------------------------------------------------------------
def sembrar_demo():
    """Costos e imprevistos ficticios. Solo en obras de ejemplo que todavía no tienen parámetros."""
    with db.conexion() as con:
        for codigo, (gasto, material) in OBRA_DEMO.items():
            f = con.execute("SELECT inicio FROM ficha_obra WHERE obra=?", (codigo,)).fetchone()
            if not f:
                continue
            for oficio, costo in PAGO_DEMO.items():
                trato = codigo in TRATO_DEMO and "eramista" in oficio
                con.execute("""UPDATE rendimientos SET costo=?, pago=? WHERE obra=? AND costo IS NULL AND telefono IN
                               (SELECT telefono FROM personas WHERE oficio=?)""",
                            (TRATO_DEMO[codigo] if trato else costo, "m2" if trato else "dia", codigo, oficio))
            if con.execute("SELECT 1 FROM parametros_obra WHERE obra=?", (codigo,)).fetchone():
                continue
            con.execute("INSERT INTO parametros_obra VALUES (?, 0, 1, ?, ?)", (codigo, gasto, material))
            if codigo in IMPREVISTOS_DEMO:
                tipo, desde, hasta, motivo = IMPREVISTOS_DEMO[codigo]
                dia = [(date.fromisoformat(f["inicio"]) + timedelta(n)).isoformat() for n in (desde, hasta)]
                con.execute("""INSERT INTO imprevistos (obra, tipo, nombre, lotes, desde, hasta, motivo, creado_en)
                               VALUES (?, ?, '', '[]', ?, ?, ?, ?)""", (codigo, tipo, *dia, motivo, base.utc()))
