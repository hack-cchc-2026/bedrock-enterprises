"""Lo que le conviene al dueño mirando todas sus obras, y aplicarlo si dice que sí."""
import json
import re
from datetime import date

from fastapi import HTTPException

from .. import db, obras, optimizador
from . import base, datos, estimacion, es_demo, imprevistos, proceso
from . import modelos as m
from .base import pesos


def _cargar(tel: str) -> tuple[dict, dict]:
    """(código → obra para el motor, código → vista). Solo obras con todos sus costos: si no, no se puede comparar."""
    motor_, vistas = {}, {}
    for v in datos.mis_obras(tel):
        o, _, gente, p, _ = estimacion.cargar(v)
        if not estimacion._sin_dato(gente, p) and v.faltan > 0:
            motor_[v.codigo], vistas[v.codigo] = o, v
    return motor_, vistas


def _planes(vistas) -> dict[str, int]:
    return {c: e.dinero.plan for c, v in vistas.items() if (e := estimacion.estimar(v)).dinero}


def _nombres(tels) -> str:
    n = [datos.nombre(t) for t in tels]
    return n[0] if len(n) == 1 else f"{', '.join(n[:-1])} y {n[-1]}"


def _corto(x: optimizador.Medida, vistas) -> str:
    destino = vistas[x.obra].corto
    if x.tipo == "mover":
        quien = datos.nombre(x.personas[0]) if len(x.personas) == 1 else f"{len(x.personas)} personas"
        return f"Mueve a {quien} a {destino} {estimacion.n_dias(x.dias)}."
    return f"Trabaja los sábados en {destino}." if x.tipo == "sabado" else f"Pide {estimacion.n_dias(x.dias)} más de plazo en {destino}."


def _hablado(x: optimizador.Medida, vistas) -> tuple[str, str]:
    """(qué hacer, por qué)."""
    destino = vistas[x.obra].corto
    a, d = x.antes[x.obra], x.despues[x.obra]
    if x.tipo == "mover":
        origen = vistas[x.origen].corto
        que = f"Mueve a {_nombres(x.personas)} de {origen} a {destino}, {imprevistos.rango(x.desde, x.hasta)}."
        dias = a.dias - d.dias
        por = f"{destino} {'termina ' + estimacion.n_dias(dias) + ' de trabajo antes' if dias > 0 else 'gana más'}"
        oa, od = x.antes[x.origen], x.despues[x.origen]
        if od.termino == oa.termino and od.utilidad >= oa.utilidad:
            por += f" y {origen} no pierde nada."
        else:
            dif = oa.utilidad - od.utilidad
            por += f". {origen} " + (f"deja de ganar {pesos(dif)}" if dif > 0 else "no pierde plata") + (
                f" y termina el {estimacion.fecha(od.termino)}" if od.termino != oa.termino else "") + ", pero en total conviene."
        return que, por
    if x.tipo == "sabado":
        return (f"Trabaja los sábados en {destino}.",
                f"Termina el {estimacion.fecha(d.termino)} en vez del {estimacion.fecha(a.termino)} y pagas menos multa. "
                "Ya descuenta el recargo de quienes van por día. Acuérdalo antes con ellos.")
    return (f"Pide {estimacion.n_dias(x.dias)} más de plazo en {destino}.",
            f"Es lo que atrasaron la obra las zonas sin entregar o detenida. Si la causa es de la constructora, te ahorras "
            f"{pesos(x.mejora)} de multa.")


def recomendar(tel: str, foco: str | None = None, cuantas=3) -> list[m.Recomendacion]:
    """Solo lo que vale la pena para el tamaño del negocio. Vacía si no conviene mover nada."""
    motor_, vistas = _cargar(tel)
    if foco and foco not in motor_:
        return []
    planes = _planes(vistas)
    lista = [x for x in optimizador.optimizar(motor_, foco) if optimizador.vale_la_pena(x, planes)]
    salida = []
    for x in optimizador.mejores(lista, cuantas):
        que, por = _hablado(x, vistas)
        accion = {"tipo": x.tipo, "obra": x.obra, "origen": x.origen, "personas": list(x.personas),
                  "desde": x.desde and x.desde.isoformat(), "hasta": x.hasta and x.hasta.isoformat()}
        salida.append(m.Recomendacion(
            id=_guardar(tel, accion) if x.tipo != "plazo" else None, tipo=x.tipo, que=que, corto=_corto(x, vistas), por=por, mejora=x.mejora,
            obras=[m.AntesDespues(obra=vistas[c].corto, antes=x.antes[c].utilidad, despues=x.despues[c].utilidad,
                                  termino_antes=x.antes[c].termino, termino_despues=x.despues[c].termino) for c in x.antes]))
    return salida


def _guardar(tel: str, accion: dict) -> int:
    """La misma propuesta conserva su número: el panel pregunta seguido."""
    texto = json.dumps(accion, sort_keys=True)
    with db.conexion() as con:
        f = con.execute("SELECT id FROM propuestas WHERE telefono=? AND datos=?", (tel, texto)).fetchone()
        return f[0] if f else con.execute("INSERT INTO propuestas (telefono, datos, creado_en) VALUES (?, ?, ?)",
                                          (tel, texto, base.utc())).lastrowid


# --- Aplicar --------------------------------------------------------------
def aplicar(tel: str, id_: int) -> dict:
    """Hace el cambio en las obras. Devuelve {texto, deshacer, personas}. Solo si todavía conviene."""
    with db.conexion() as con:
        f = con.execute("SELECT datos FROM propuestas WHERE id=? AND telefono=?", (id_, tel)).fetchone()
    if not f:
        raise HTTPException(404, "Esa propuesta ya no está disponible.")
    x = json.loads(f[0])
    motor_, vistas = _cargar(tel)
    if not {x["obra"], x["origen"]} - {None} <= vistas.keys():
        raise HTTPException(409, "Las obras cambiaron y esa propuesta ya no sirve.")
    if x["tipo"] == "sabado":
        antes = estimacion.estimar(vistas[x["obra"]])
        p = antes.parametros
        estimacion.ajustar(tel, x["obra"], p.model_copy(update={"sabado": True}))
        with db.conexion() as con:
            con.execute("DELETE FROM propuestas WHERE id=?", (id_,))
        v = datos.mi_obra(tel, x["obra"])
        return {"texto": f"✅ *Listo: sábados en {v.corto}*\n\n" + "\n".join(imprevistos.numeros(v, antes, estimacion.estimar(v)))
                + "\n\nAcuérdalo con la cuadrilla. Para volver atrás, cámbialo en Costos y calendario.", "deshacer": None, "personas": []}

    vigente = next((y for y in optimizador.optimizar(motor_, x["obra"]) if y.tipo == "mover" and y.origen == x["origen"]
                    and y.obra == x["obra"] and set(y.personas) == set(x["personas"])
                    and (y.desde.isoformat(), y.hasta.isoformat()) == (x["desde"], x["hasta"])), None)
    if not vigente:
        raise HTTPException(409, "Las obras cambiaron y ese movimiento ya no conviene. Pide una recomendación nueva.")
    a, b = vistas[x["origen"]], vistas[x["obra"]]
    antes = {c: estimacion.estimar(v) for c, v in ((a.codigo, a), (b.codigo, b))}
    cifras = proceso.cifras_de(b.codigo)
    grupo, nuevos = f"mover-{id_}", []
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("DELETE FROM propuestas WHERE id=?", (id_,)).rowcount:  # doble toque
            raise HTTPException(409, "Ese cambio ya se hizo.")
        for t in x["personas"]:
            r = con.execute("SELECT * FROM rendimientos WHERE obra=? AND telefono=?", (a.codigo, t)).fetchone()
            quien = datos.nombre(t)
            for obra, tipo, m2, costo, pago, motivo in (
                    (a.codigo, "falta", None, None, "dia", f"{quien} trabaja en {b.corto}"),
                    (b.codigo, "refuerzo", r["m2_dia"], r["costo"], r["pago"], f"{quien} viene de {a.corto}")):
                nuevos.append(con.execute(
                    """INSERT INTO imprevistos (obra, tipo, persona, nombre, lotes, desde, hasta, m2, costo, pago, motivo, creado_en, grupo)
                       VALUES (?, ?, ?, ?, '[]', ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (obra, tipo, t, quien if tipo == "refuerzo" else "", x["desde"], x["hasta"], m2, costo, pago, motivo,
                     base.utc(), grupo)).lastrowid)
    deshacer = imprevistos.guardar_deshacer(tel, b.codigo, {"nuevos": nuevos, "antes": [], "frentes": [], "problemas": []})
    n = len(x["personas"])
    cuando = imprevistos.rango(date.fromisoformat(x["desde"]), date.fromisoformat(x["hasta"]))
    proceso.suceso(b.codigo, datos.nombre(tel), f"{n} {'persona pasa' if n == 1 else 'personas pasan'} a {b.corto}",
                   f"{_nombres(x['personas'])}, {cuando}", antes=cifras, pasos=[
                       ("calculo", "Volvió a calcular las dos obras", f"{a.corto} y {b.corto}")])
    partes = [f"✅ *Cambio hecho*\n\n{_nombres(x['personas'])}: de {a.corto} a {b.corto}, "
              f"{imprevistos.rango(date.fromisoformat(x['desde']), date.fromisoformat(x['hasta']))}."]
    for c in (b.codigo, a.codigo):
        v = datos.mi_obra(tel, c)
        partes.append(f"*{v.corto}*\n" + "\n".join(imprevistos.numeros(v, antes[c], estimacion.estimar(v))))
    return {"texto": "\n\n".join(partes), "deshacer": deshacer, "personas": x["personas"]}


async def avisar_equipo(tel: str, deshacer: int) -> str:
    """Les escribe a los que se mueven. Solo cuando el dueño lo pide."""
    from .. import whatsapp
    with db.conexion() as con:
        f = con.execute("SELECT datos FROM deshacer WHERE id=? AND telefono=?", (deshacer, tel)).fetchone()
        ids = json.loads(f[0])["nuevos"] if f else []
        filas = [dict(x) for i in ids for x in con.execute("SELECT * FROM imprevistos WHERE id=? AND tipo='refuerzo'", (i,))]
    if not filas:
        return "Ese cambio ya no está vigente, así que no le escribí a nadie."
    si, no = [], []
    for x in filas:
        plan = next(p for p in obras.asignaciones(tel, "responsable") if p.codigo == x["obra"])
        texto = (f"Hola. Tu jefe te pide trabajar en *{datos.corto(plan.nombre)}*, {imprevistos.rango(date.fromisoformat(x['desde']), date.fromisoformat(x['hasta']))}. "
                 "Esos días mándame los avances de esa obra por aquí mismo.")
        puede = es_demo(x["persona"]) or base.escribio_hace_poco(x["persona"])
        llego = puede and await whatsapp.enviar_texto(x["persona"], texto)
        (si if llego else no).append(datos.nombre(x["persona"]))
    t = f"Listo, le avisé a {' y a '.join(si)}." if si else ""
    return (t + (f"\nNo pude escribirle a {' ni a '.join(no)}: hace más de un día que no me escribe. Llámalo." if no else "")).strip()


# --- En palabras, para WhatsApp -------------------------------------------
def _linea(r: m.Recomendacion) -> str:
    return f"{r.que}\nGanas *{pesos(r.mejora)}* más en total."


def _pierden(vistas) -> list[tuple[str, int]]:
    return [(v.corto, -e.dinero.utilidad) for v in vistas.values() if (e := estimacion.estimar(v)).dinero and e.dinero.utilidad < 0]


def nota(vistas) -> str:
    """Cuando ningún movimiento vale la pena. Si una obra pierde, dice qué queda por hacer."""
    t = "Revisé tus obras juntas: mover gente, trabajar sábados o pedir plazo no te deja una diferencia que valga la pena."
    if malas := _pierden(vistas):
        t += (" " + " y ".join(f"{n} pierde {pesos(x)}" for n, x in malas) + ". Lo que queda ahí es negociar el precio o el plazo "
              "con la constructora, o bajar los gastos de cada día.")
    return t


def panel(tel: str) -> m.Recomendaciones:
    lista, (motor_, vistas) = recomendar(tel), _cargar(tel)
    return m.Recomendaciones(lista=lista, comparables=len(motor_), nota="" if lista else nota(vistas))


def mensaje(tel: str) -> dict:
    """Para «¿qué me conviene?» y la fila del menú."""
    motor_, vistas = _cargar(tel)
    if not motor_:
        return {"texto": "Para recomendarte algo necesito saber cuánto le pagas a cada uno y tus gastos. Anótalos en el panel."}
    lista = recomendar(tel)
    if not lista:
        titulo = "🟡 *Mover gente no lo arregla*" if any(_pierden(vistas)) else "🟢 *Déjalo como está*"
        return {"texto": f"{titulo}\n\n{nota(vistas)}", "botones": [("menu", "Ver mis obras")]}
    t = "💡 *Lo que más te conviene*\n\n" + "\n\n".join(
        (f"*{i}.* " if len(lista) > 1 else "") + _linea(r) for i, r in enumerate(lista, 1))
    botones = [(f"hacer:{r.id}", f"Hacer el {i}" if len(lista) > 1 else "Hacer ese cambio")
               for i, r in enumerate(lista, 1) if r.id][:3]
    return {"texto": t, "botones": botones or [("menu", "Ver mis obras")]}


def para_aviso(tel: str, codigo: str) -> m.Recomendacion | None:
    """La mejor medida que toca a esta obra. None si no hay una que valga la pena."""
    return next(iter(recomendar(tel, codigo, 1)), None)


def para_chat(tel: str) -> str:
    por = "\n".join(r.por for r in recomendar(tel))
    return re.sub(r"[*]", "", mensaje(tel)["texto"]) + f"\n{por}" + "\nPara aplicarlo, que escriba «qué me conviene» y toque el botón."
