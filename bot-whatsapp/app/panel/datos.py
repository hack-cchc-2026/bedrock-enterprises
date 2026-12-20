"""Todo número del panel sale de aquí, y aquí sale de obras.resumen."""
import json
import math
import os
import re
from datetime import date, timedelta
from types import SimpleNamespace

from fastapi import HTTPException

from .. import db, obras
from . import base, es_demo
from . import modelos as m
from .base import cuando, numero, pesos

ESTADOS = {"anterior": "reconocido", "listo": "listo", "sin respaldo": "respaldo",
           "parcial": "ejecucion", "pendiente": "pendiente"}
SIGUIENTES = {"por_preparar": ["preparado"], "preparado": ["presentado"],
              "presentado": ["observado", "aprobado"], "observado": ["presentado"],
              "aprobado": ["facturado"], "facturado": ["pagado"], "pagado": []}
ESPERANDO = {"presentado", "observado", "aprobado", "facturado"}
FRENADO = "ya reconocido en un corte anterior"
CATEGORIAS = {"alimentacion": "Comida", "combustible": "Combustible", "transporte": "Transporte",
              "peajes_estacionamiento": "Peajes y estacionamiento",
              "materiales_herramientas": "Materiales y herramientas", "alojamiento": "Alojamiento",
              "insumos_oficina": "Oficina", "otro": "Otros"}


def corto(nombre: str) -> str:
    """«Parque Los Boldos» → «Los Boldos», como se dice hablando."""
    return re.sub(r"^\w+ (?=(Los|Las|El|La) )", "", nombre)


def nombre(tel: str) -> str:
    with db.conexion() as con:
        fila = con.execute("SELECT nombre FROM personas WHERE telefono=?", (tel,)).fetchone()
    return fila[0] if fila else f"Teléfono terminado en {tel[-4:]}"


def nombres() -> dict[str, m.Reportero]:
    with db.conexion() as con:
        return {f["telefono"]: f for f in con.execute("SELECT * FROM personas")}


def _quien(personas, tel):
    return personas[tel]["nombre"] if tel in personas else f"Teléfono terminado en {tel[-4:]}"


# --- Cálculos -------------------------------------------------------------
def liquidar(centesimas: int, plan: obras.Plan) -> tuple[int, int, int, int]:
    """Bruto, devolución, retención y neto con los redondeos y topes de obras.resumen."""
    bruto = (centesimas * plan.precio_m2 + 50) // 100
    devolucion = min(plan.saldo_anticipo, (bruto * plan.devolucion_pct + 50) // 100)
    retencion = min(bruto - devolucion, (bruto * plan.retencion_pct + 50) // 100)
    return bruto, devolucion, retencion, bruto - devolucion - retencion


def plazo(real: float, esperado: float) -> str:
    dif = real - esperado
    if dif >= 5:
        return "adelantada"
    if dif > -5:
        return "en_plazo"
    return "atencion" if dif >= -15 else "atrasada"


def dias_habiles(desde: date, hasta: date) -> int:
    return sum((desde + timedelta(d)).weekday() < 5 for d in range((hasta - desde).days + 1))


def ver(plan: obras.Plan):
    """Estado calculado de una obra. None si todavía no tiene ficha con sus fechas."""
    with db.conexion() as con:
        ficha = con.execute("SELECT * FROM ficha_obra WHERE obra=?", (plan.codigo,)).fetchone()
        if not ficha:
            return None
        bloqueos = {f["lote"]: f["motivo"] for f in con.execute(
            "SELECT * FROM frentes WHERE obra=? AND bloqueado=1", (plan.codigo,))}
        cobro = con.execute("SELECT * FROM cobros WHERE obra=? AND corte=?",
                            (plan.codigo, plan.corte)).fetchone()
        # También cuentan los cortes anteriores
        suyos = con.execute("SELECT estado, neto FROM cobros WHERE obra=?", (plan.codigo,)).fetchall()
    r = obras.resumen(plan)
    inicio, termino = date.fromisoformat(ficha["inicio"]), date.fromisoformat(ficha["termino"])
    hoy = base.hoy()

    lotes, listo, trabado = {}, 0, 0
    for x in r["lotes"]:
        estado, area = ESTADOS[x["estado"]], round(x["m2"] * 100)
        # Lo terminado manda: un bloqueo antiguo no esconde trabajo ya hecho
        if x["departamento"] in bloqueos and estado in ("pendiente", "ejecucion"):
            estado = "bloqueado"
        listo += area if estado == "listo" else 0
        trabado += area if estado == "respaldo" else 0
        lotes[x["departamento"]] = SimpleNamespace(
            lote=x["departamento"], piso=x["departamento"][:-2] or "0", estado=estado, pct=x["porcentaje"],
            area=area, m2=x["m2"], respaldo=x["respaldo"], revisado_en=x["revisado_en"],
            motivo=bloqueos.get(x["departamento"]) if estado == "bloqueado" else None)

    neto = r["neto_estimado"]
    total = sum(x.area for x in lotes.values())
    avance = round(r["instalado_m2"] * 10000 / total, 1)
    dias = max(1, (termino - inicio).days)
    esperado = round(min(100, max(0, (hoy - inicio).days * 100 / dias)), 1)
    faltan = total / 100 - r["instalado_m2"]
    congelados = set()
    if cobro:
        congelados = {e["lote"] for e in json.loads(cobro["detalle"])["entra"]}

    for x in lotes.values():
        con_este, sin_este = listo + (x.area if x.estado != "listo" else 0), listo - (x.area if x.estado == "listo" else 0)
        x.vale = 0 if x.estado == "reconocido" else liquidar(con_este, plan)[3] - liquidar(sin_este, plan)[3]
        x.congelado = x.lote in congelados and cobro["estado"] != "observado"

    ya_presentado = cobro["neto"] if cobro and cobro["estado"] != "preparado" else 0
    return SimpleNamespace(
        plan=plan, codigo=plan.codigo, nombre=plan.nombre, corto=corto(plan.nombre), ficha=ficha,
        inicio=inicio, termino=termino, fecha_corte=date.fromisoformat(ficha["fecha_corte"]),
        resumen=r, lotes=lotes, avance=avance, esperado=esperado, plazo=plazo(avance, esperado),
        faltan=round(faltan, 2), meta=round(faltan / max(1, dias_habiles(hoy, termino)), 2),
        listo=max(0, neto - ya_presentado),
        trabado=liquidar(listo + trabado, plan)[3] - neto, cobro=cobro,
        esperando=sum(f["neto"] for f in suyos if f["estado"] in ESPERANDO),
        pagado=sum(f["neto"] for f in suyos if f["estado"] == "pagado"))


def mis_obras(tel: str, rol="responsable") -> list:
    return [v for v in map(ver, obras.asignaciones(tel, rol)) if v]


def mi_obra(tel: str, codigo: str, rol="responsable"):
    plan = next((p for p in obras.asignaciones(tel, rol) if p.codigo == codigo), None)
    v = ver(plan) if plan else None
    if not v:
        raise HTTPException(404, "No encontramos esa obra")
    return v


# --- Mensajes -------------------------------------------------------------
def reportes(codigo: str) -> list[dict]:
    """Del más nuevo al más viejo. Las consultas («otro») no son parte de la obra."""
    with db.conexion() as con:
        filas = con.execute(
            """SELECT mensaje, telefono, recibido, original, motivo, lectura, incremento FROM reportes
               WHERE obra=? AND motivo!='Fuera de alcance' ORDER BY recibido DESC""", (codigo,)).fetchall()
    return [{**f, "lectura": json.loads(f["lectura"]) if f["lectura"] else None} for f in filas]


def _terminaria(faltan: float, m2_dia: float, desde: date) -> date:
    """Desde el día siguiente, de lunes a viernes y siempre al mismo ritmo."""
    quedan, fin = math.ceil(round(faltan / m2_dia, 6)), desde
    while quedan:
        fin += timedelta(1)
        quedan -= fin.weekday() < 5
    return fin


def cuadrilla(v) -> m.Cuadrilla:
    """Quiénes trabajan en la obra y lo que el dueño espera de cada uno por día."""
    with db.conexion() as con:
        filas = con.execute(
            """SELECT e.telefono, p.nombre, p.oficio, r.m2_dia FROM equipo e
               LEFT JOIN personas p USING (telefono)
               LEFT JOIN rendimientos r ON r.obra=e.obra AND r.telefono=e.telefono
               WHERE e.obra=? AND e.rol='maestro'
               ORDER BY coalesce(r.m2_dia, -1) DESC, e.telefono LIKE '000%', p.nombre""", (v.codigo,)).fetchall()
    ultimos, hoy = {}, base.hoy()
    for r in reportes(v.codigo):  # del más nuevo al más viejo
        ultimos.setdefault(r["telefono"], r["recibido"])
    total = sum(f["m2_dia"] or 0 for f in filas)
    ya_hoy = any((r["incremento"] or 0) > 0 and base.local(r["recibido"]).date() == hoy for r in reportes(v.codigo))
    fin = _terminaria(v.faltan, total, hoy if ya_hoy else hoy - timedelta(1)) if total and v.faltan > 0 else None
    return m.Cuadrilla(
        m2_dia=round(total, 1), termino=fin, desfase=(fin - v.termino).days if fin else None,
        personas=[m.Integrante(
            id=base.ficha_de(f["telefono"]), nombre=f["nombre"] or f"Teléfono terminado en {f['telefono'][-4:]}",
            oficio=f["oficio"] or "Sin oficio anotado", m2_dia=f["m2_dia"], ultimo_en=ultimos.get(f["telefono"]))
            for f in filas])


def ritmo(v) -> m.Ritmo:
    """m² por día hábil de toda la cuadrilla, y cuándo terminaría si sigue igual. Es un promedio, sin IA.

    Los días parados cuentan: si hubo días sin cancha, el ritmo baja y la fecha se corre.
    """
    por_dia = {}
    for r in reportes(v.codigo):
        d = base.local(r["recibido"]).date()
        por_dia[d] = por_dia.get(d, 0) + (r["incremento"] or 0)
    con_avance, hoy = sum(x > 0 for x in por_dia.values()), base.hoy()
    # Hoy cuenta solo si ya anotaron avance: en la mañana no se castiga el ritmo
    ultimo = hoy if por_dia.get(hoy, 0) > 0 else hoy - timedelta(1)
    habiles, hecho = dias_habiles(v.inicio, ultimo), v.resumen["instalado_m2"]
    if con_avance < 3 or not habiles or hecho <= 0:
        return m.Ritmo(dias_con_avance=con_avance, m2_dia=None, termino=None, desfase=None)
    por_habil = hecho / habiles
    if v.faltan <= 0:
        return m.Ritmo(dias_con_avance=con_avance, m2_dia=round(por_habil, 1), termino=None, desfase=None)
    fin = _terminaria(v.faltan, por_habil, ultimo)
    return m.Ritmo(dias_con_avance=con_avance, m2_dia=round(por_habil, 1), termino=fin, desfase=(fin - v.termino).days)


def _mensaje(personas, r) -> m.Mensaje:
    return m.Mensaje(quien=_quien(personas, r["telefono"]), texto=r["original"], creado_en=r["recibido"])


def primera_frase(t: str) -> str:
    return re.split(r"\.\s", t.strip())[0].rstrip(".")


def _resultado(r) -> str:
    if r["motivo"] == "Pendiente de interpretación":
        return "Catena lo está leyendo."
    if FRENADO in r["motivo"]:
        return f"Frenado: el {r['motivo'].split()[0]} ya se cobró en un corte anterior. No cambió nada."
    if r["motivo"] and r["lectura"] and r["lectura"]["incidencia"] and not r["lectura"]["avances"]:
        return f"Dejó abierto el problema: {primera_frase(r['lectura']['incidencia'])}."
    if r["motivo"] == "Información incompleta":
        return "Faltó decir el departamento o cuánto. Se le preguntó y no cambió nada."
    if r["motivo"]:
        return f"Hay que revisarlo. {r['motivo']}. No cambió nada."
    inc = (r["incremento"] or 0) / 100
    partes = [f"Anotó {numero(inc)} m² nuevos" if inc > 0 else
              f"Bajó el avance en {numero(-inc)} m²" if inc < 0 else "Sin metros nuevos"]
    if r["lectura"] and r["lectura"]["incidencia"]:
        partes.append(f"dejó abierto el problema: {primera_frase(r['lectura']['incidencia'])}")
    return " y ".join(partes) + "."


def _actividad(personas, r) -> dict:
    return dict(id=r["mensaje"], quien=_quien(personas, r["telefono"]), texto=r["original"], creado_en=r["recibido"],
                resultado=_resultado(r), frenado=FRENADO in r["motivo"])


def problemas(codigo: str) -> list[m.Problema]:
    personas = nombres()
    with db.conexion() as con:
        filas = con.execute(
            """SELECT p.id, p.texto, r.telefono, r.recibido FROM problemas p
               JOIN reportes r ON r.mensaje=p.mensaje
               WHERE p.obra=? AND resuelto_en IS NULL ORDER BY p.id DESC""", (codigo,)).fetchall()
    return [m.Problema(id=f["id"], texto=primera_frase(f["texto"]), quien=_quien(personas, f["telefono"]),
                       creado_en=f["recibido"]) for f in filas]


def reportaron_hoy(codigo: str) -> list[m.Reportero]:
    """Quién escribió hoy. Un mensaje no prueba asistencia."""
    personas = nombres()
    with db.conexion() as con:
        filas = con.execute(
            """SELECT telefono, max(recibido) ultimo FROM (
                   SELECT telefono, recibido FROM reportes WHERE obra=:o AND motivo!='Fuera de alcance'
                   UNION ALL SELECT c.telefono, e.creado_en FROM evidencias e
                   JOIN conversaciones c ON c.id=e.mensaje WHERE e.obra=:o)
               WHERE telefono IN (SELECT telefono FROM equipo WHERE obra=:o AND rol='maestro')
               GROUP BY telefono ORDER BY ultimo DESC""", {"o": codigo}).fetchall()
    return [m.Reportero(nombre=_quien(personas, f["telefono"]),
                        oficio=personas[f["telefono"]]["oficio"] if f["telefono"] in personas else "",
                        ultimo_en=f["ultimo"])
            for f in filas if base.local(f["ultimo"]).date() == base.hoy()]


def maestro_de(plan: obras.Plan, lote: str | None = None) -> str:
    """A quién se le pide la foto: el último maestro que habló de ese departamento, o el de la obra."""
    with db.conexion() as con:
        equipo = {f[0] for f in con.execute(
            "SELECT telefono FROM equipo WHERE obra=? AND rol='maestro'", (plan.codigo,))}
    from . import demo
    if not demo.simulando():  # si la obra tiene un maestro real, no se le pide nada a los ficticios
        equipo = {t for t in equipo if not es_demo(t)} or equipo
    suyos = [r for r in reportes(plan.codigo) if r["telefono"] in equipo]
    for r in suyos:
        if not lote or menciona(r["original"], lote):
            return r["telefono"]
    return suyos[0]["telefono"] if suyos else sorted(equipo or plan.maestros)[0]


def quien_aviso(problema: int) -> tuple[str, str] | None:
    """El maestro que informó un problema y qué dijo. None si fue un personaje ficticio."""
    with db.conexion() as con:
        f = con.execute("""SELECT r.telefono, p.texto FROM problemas p JOIN reportes r USING (mensaje)
                           WHERE p.id=?""", (problema,)).fetchone()
    return (f["telefono"], primera_frase(f["texto"])) if f and not es_demo(f["telefono"]) else None


def menciona(texto: str, lote: str) -> bool:
    return bool(re.search(rf"(?<!\w){lote}(?!\w)", texto))


def evidencias(codigo: str) -> dict[str, list[m.Evidencia]]:
    salida: dict[str, list[m.Evidencia]] = {}
    with db.conexion() as con:
        for f in con.execute("SELECT * FROM evidencias WHERE obra=? ORDER BY id DESC", (codigo,)):
            salida.setdefault(f["lote"], []).append(m.Evidencia(
                id=f["id"], url=f"/panel/api/archivo/e{f['id']}", nota=f["nota"], creado_en=f["creado_en"]))
    return salida


def que_falta(codigo: str, lote: str) -> str:
    return "falta revisar la foto que llegó" if lote in evidencias(codigo) else "falta la foto o el acta"


# --- Cobro ----------------------------------------------------------------
def _frenados(v) -> list[m.Frenado]:
    personas, salida = nombres(), []
    for r in reportes(v.codigo):
        if FRENADO in r["motivo"]:
            lote = r["motivo"].split()[0]
            salida.append(m.Frenado(lote=lote, bruto=liquidar(v.lotes[lote].area, v.plan)[0],
                                    mensaje=_mensaje(personas, r)))
    return salida


def _por_que_fuera(codigo, x) -> str:
    return {"respaldo": f"Está terminado, pero {que_falta(codigo, x.lote)}.",
            "ejecucion": f"Va en {x.pct}%. Entra cuando esté terminado.",
            "pendiente": "Todavía no empieza.",
            "bloqueado": x.motivo or "No se puede trabajar.",
            "reconocido": "Ya entró en un cobro anterior."}[x.estado]


def armar_cobro(v) -> m.Cobro:
    """Lo que se puede cobrar ahora mismo, antes de aprobar."""
    r, plan = v.resumen, v.plan
    return m.Cobro(
        id=None, obra=v.codigo, nombre=v.nombre, constructora=v.ficha["constructora"],
        corte=m.Corte(nombre=plan.corte, fecha=v.fecha_corte), estado="por_preparar",
        siguientes=SIGUIENTES["por_preparar"] if r["neto_estimado"] else [],
        precio_m2=plan.precio_m2, devolucion_pct=plan.devolucion_pct, retencion_pct=plan.retencion_pct,
        m2=r["presentable_m2"], bruto=r["bruto"], devolucion=r["devolucion"], retencion=r["retencion"],
        neto=r["neto_estimado"], trabado=v.trabado,
        entra=[m.LineaEntra(lote=x.lote, m2=x.m2, bruto=liquidar(x.area, plan)[0], respaldo=x.respaldo)
               for x in v.lotes.values() if x.estado == "listo"],
        fuera=[m.LineaFuera(lote=x.lote, m2=x.m2, pct=x.pct, estado=x.estado, motivo=_por_que_fuera(v.codigo, x))
               for x in v.lotes.values() if x.estado != "listo"],
        frenados=_frenados(v), historial=[], observacion=None)


def _observacion(v, paso) -> m.Observacion:
    lote = paso["lote"]
    x = v.lotes.get(lote) if lote else None
    fotos = evidencias(v.codigo).get(lote, []) if lote else []
    if x and x.respaldo:
        revisado = base.local(x.revisado_en).date() if x.revisado_en else None
        texto = (f"Hola. Sobre el departamento {lote} de {v.nombre}: son {numero(x.m2)} m² terminados. "
                 f"El respaldo es: {x.respaldo}"
                 + (f", revisado el {revisado.day} de {base.MESES[revisado.month - 1]}" if revisado else "")
                 + (f". Tenemos {len(fotos)} foto{'s' if len(fotos) > 1 else ''} para enviarles" if fotos else "")
                 + ". ¿Nos confirman si con esto queda aceptado?")
    elif x:
        texto = (f"Hola. Sobre el departamento {lote} de {v.nombre}: vamos a juntar el respaldo "
                 "que falta y se lo mandamos.")
    else:
        texto = (f"Hola. Recibimos la observación del cobro de {v.nombre}, {v.plan.corte}. "
                 "¿Nos indican a qué departamento corresponde para mandarles el respaldo?")
    return m.Observacion(lote=lote, nota=paso["nota"], respaldo=x.respaldo if x else None,
                         evidencias=fotos, respuesta=texto)


def cobro_de(v) -> m.Cobro:
    if not v.cobro:
        return armar_cobro(v)
    c = m.Cobro.model_validate_json(v.cobro["detalle"])
    with db.conexion() as con:
        pasos = con.execute("SELECT * FROM cobro_historial WHERE cobro=? ORDER BY rowid",
                            (v.cobro["id"],)).fetchall()
    c.id, c.estado, c.siguientes = v.cobro["id"], v.cobro["estado"], SIGUIENTES[v.cobro["estado"]]
    c.frenados, c.trabado = _frenados(v), v.trabado  # lo único que sigue vivo tras aprobar
    c.historial = [m.PasoCobro(**{k: p[k] for k in ("estado", "nota", "quien", "creado_en")}) for p in pasos]
    if c.estado == "observado":
        c.observacion = _observacion(v, next(p for p in reversed(pasos) if p["estado"] == "observado"))
    return c


def cobro(tel: str, codigo: str) -> m.Cobro:
    return cobro_de(mi_obra(tel, codigo))


def cobros(tel: str) -> m.Cobros:
    vistas = mis_obras(tel)
    vistas.sort(key=lambda v: v.fecha_corte)
    anteriores = []
    with db.conexion() as con:
        for v in vistas:
            for f in con.execute(
                """SELECT c.*, (SELECT max(creado_en) FROM cobro_historial WHERE cobro=c.id) ultimo
                   FROM cobros c WHERE obra=? AND corte!=? ORDER BY id DESC""", (v.codigo, v.plan.corte)):
                anteriores.append(m.CobroAnterior(id=f["id"], obra=v.codigo, nombre=v.nombre, corte=f["corte"],
                                                  estado=f["estado"], neto=f["neto"], actualizado_en=f["ultimo"]))
    return m.Cobros(listo=sum(v.listo for v in vistas), esperando_pago=sum(v.esperando for v in vistas),
                    obras=[cobro_de(v) for v in vistas], anteriores=anteriores)


# --- Gastos ---------------------------------------------------------------
def clave_boleta(b) -> tuple | None:
    clave = (re.sub(r"[^0-9kK]", "", b["rut_emisor"] or "").upper(), (b["folio"] or "").strip().lstrip("0"))
    return clave if all(clave) else None


def boletas(tel: str, anuladas=False) -> list[dict]:
    """Boletas del equipo del dueño. Una asignada a la obra de otro dueño no se muestra."""
    with db.conexion() as con:
        filas = [dict(f) for f in con.execute(
            """WITH mias AS (SELECT obra FROM equipo WHERE telefono=:t AND rol='responsable')
               SELECT b.*, g.obra FROM boletas b LEFT JOIN gasto_obra g ON g.boleta=b.id
               WHERE (b.anulada=0 OR :a) AND b.es_documento_valido=1
                 AND b.telefono IN (SELECT telefono FROM equipo WHERE obra IN mias)
                 AND (g.obra IS NULL OR g.obra IN mias)
               ORDER BY b.id""", {"t": tel, "a": anuladas})]
    primeras = {}
    for f in filas:
        clave = clave_boleta(f)
        f["repetida_de"] = primeras.setdefault(clave, f["id"]) if clave else None
        if f["repetida_de"] == f["id"]:
            f["repetida_de"] = None
    return filas[::-1]


def gastos(tel: str) -> m.Gastos:
    filas, personas = boletas(tel), nombres()
    mias = {p.codigo: p.nombre for p in obras.asignaciones(tel, "responsable")}
    cuentan = [f for f in filas if not f["repetida_de"]]

    def agrupar(clave, nombre_de):
        grupos = {}
        for f in cuentan:
            g = grupos.setdefault(f[clave] or "", [0, 0])
            g[0] += f["monto_total"] or 0
            g[1] += 1
        return [m.TotalPor(clave=k, nombre=nombre_de(k), total=t, cantidad=n)
                for k, (t, n) in sorted(grupos.items(), key=lambda x: -x[1][0])]

    return m.Gastos(
        total=sum(f["monto_total"] or 0 for f in cuentan),
        sin_obra=sum(not f["obra"] for f in cuentan), repetidas=len(filas) - len(cuentan),
        por_obra=agrupar("obra", lambda k: mias.get(k, "Sin obra")),
        por_categoria=agrupar("categoria", lambda k: CATEGORIAS.get(k, "Otros")),
        obras=[m.OpcionObra(codigo=k, nombre=n) for k, n in mias.items()],
        boletas=[m.Boleta(
            id=f["id"], comercio=f["razon_social"] or "Comercio sin identificar", folio=f["folio"],
            fecha=f["fecha_emision"] or f["recibido_en"][:10], total=f["monto_total"],
            categoria=CATEGORIAS.get(f["categoria"], "Otros"), obra=f["obra"],
            quien=_quien(personas, f["telefono"]),
            foto=f"/panel/api/archivo/b{f['id']}" if f["archivo"] and not f["transcripcion"] else None,
            dictado=f["transcripcion"], repetida_de=f["repetida_de"]) for f in filas])


def archivo(tel: str, id: str) -> str:
    """Solo archivos de las obras del dueño: e = evidencia, b = boleta, c = chat de la demo."""
    ruta, partes = None, re.fullmatch(r"([ebc])([\w-]{1,80})", id)
    if partes and partes[1] == "b" and partes[2].isdigit():
        ruta = next((b["archivo"] for b in boletas(tel) if b["id"] == int(partes[2])), None)
    elif partes:
        with db.conexion() as con:
            if partes[1] == "e":
                fila = con.execute(
                    """SELECT archivo FROM evidencias WHERE id=? AND obra IN
                       (SELECT obra FROM equipo WHERE telefono=? AND rol='responsable')""",
                    (partes[2], tel)).fetchone()
            else:
                fila = con.execute("SELECT archivo FROM conversaciones WHERE id=? AND telefono LIKE '000%'",
                                   (partes[2],)).fetchone()
        ruta = fila[0] if fila else None
    if not ruta or not os.path.isfile(ruta):
        raise HTTPException(404, "No encontramos el archivo")
    return ruta


# --- Obra -----------------------------------------------------------------
def _etapas(v, cambios: int) -> list[m.Etapa]:
    estado = v.cobro["estado"] if v.cobro else "por_preparar"
    cobrado = estado not in ("por_preparar", "preparado", "observado")
    E = m.Etapa
    return [
        E(nombre="Contrato", detalle=f"{cambios} cambio{'s' if cambios > 1 else ''}" if cambios else "Sin cambios", estado="hecha"),
        E(nombre="Planificación", detalle="Lista", estado="hecha"),
        E(nombre="Instalación", detalle=f"{numero(round(v.avance))}% hecho",
          estado="hecha" if v.avance >= 100 else "ahora"),
        E(nombre="Corte", detalle=cuando(v.fecha_corte).capitalize(), estado="hecha" if v.cobro else "falta"),
        E(nombre="Cobro", estado="hecha" if cobrado else "falta" if estado == "por_preparar" else "ahora",
          detalle={"por_preparar": "Por preparar", "preparado": "Por presentar",
                   "observado": "Con observación"}.get(estado, "Presentado")),
        E(nombre="Pago", estado="hecha" if estado == "pagado" else "ahora" if cobrado else "falta",
          detalle={"pagado": "Pagado", "facturado": "Facturado", "aprobado": "Por facturar"}.get(estado, "Pendiente")),
    ]


def obra(tel: str, codigo: str) -> m.Obra:
    from . import contrato  # contrato usa datos
    v = mi_obra(tel, codigo)
    pactado = contrato.contrato(v)
    rs, fotos, personas = reportes(codigo), evidencias(codigo), nombres()
    deptos = []
    for x in v.lotes.values():
        ultimo = next((r for r in rs if menciona(r["original"], x.lote)), None)
        deptos.append(m.Departamento(
            lote=x.lote, piso=x.piso, estado=x.estado, pct=x.pct, m2=x.m2, vale_neto=x.vale, motivo=x.motivo,
            respaldo=m.Respaldo(referencia=x.respaldo, revisado_en=x.revisado_en) if x.respaldo else None,
            evidencias=fotos.get(x.lote, []), ultimo_mensaje=_mensaje(personas, ultimo) if ultimo else None,
            en_cobro=x.congelado))
    suyas = [b for b in boletas(tel) if b["obra"] == codigo and not b["repetida_de"]]
    return m.Obra(
        codigo=codigo, nombre=v.nombre, descripcion=v.ficha["descripcion"], constructora=v.ficha["constructora"],
        hoy=base.hoy(), inicio=v.inicio, termino=v.termino, avance_pct=v.avance, esperado_pct=v.esperado,
        plazo=v.plazo, meta_dia_m2=v.meta, faltan_m2=v.faltan,
        corte=m.Corte(nombre=v.plan.corte, fecha=v.fecha_corte), maestro=nombre(maestro_de(v.plan)),
        tiene_plano=codigo == "boldos", etapas=_etapas(v, len(pactado.versiones) - 1), departamentos=deptos, cobro=cobro_de(v),
        problemas=problemas(codigo), reportaron_hoy=reportaron_hoy(codigo),
        actividad=[m.Actividad(**_actividad(personas, r)) for r in rs[:12]],
        gastos=m.GastoObra(total=sum(b["monto_total"] or 0 for b in suyas), cantidad=len(suyas)), contrato=pactado, ritmo=ritmo(v),
        cuadrilla=cuadrilla(v))


# --- Inicio ---------------------------------------------------------------
def tareas(tel: str, vistas: list) -> list[m.Tarea]:
    T, A, hoy = m.Tarea, m.Accion, base.hoy()
    personas, lista = nombres(), []
    pila = lambda tel_: _quien(personas, tel_).split()[0] if tel_ in personas else "el maestro"  # noqa: E731

    for v in vistas:
        if 0 <= (v.fecha_corte - hoy).days <= 1:
            for x in v.lotes.values():
                if x.estado == "respaldo":
                    lista.append((0, T(
                        id=f"respaldo-{v.codigo}-{x.lote}", tipo="respaldo", tono="respaldo",
                        titulo=f"Falta el respaldo del {x.lote} en {v.corto}",
                        consecuencia=f"El corte es {cuando(v.fecha_corte)}. Con la foto cobras {pesos(x.vale)} más.",
                        boton=f"Pedir foto a {pila(maestro_de(v.plan, x.lote))}",
                        accion=A(tipo="pedir_foto", obra=v.codigo, lote=x.lote))))
        if v.fecha_corte == hoy and v.listo and not v.cobro:
            lista.append((1, T(id=f"cobro-{v.codigo}", tipo="cobro", tono="listo",
                               titulo=f"{v.corto} está listo para cobrar",
                               consecuencia=f"El corte es hoy. Son {pesos(v.listo)}.", boton="Revisar cobro",
                               accion=A(tipo="ir", ruta=f"/cobros/{v.codigo}"))))
        if v.plazo == "atrasada":
            lista.append((2, T(id=f"atraso-{v.codigo}", tipo="atraso", tono="bloqueado",
                               titulo=f"{v.nombre} va atrasada",
                               consecuencia=f"Lleva {numero(round(v.avance))}% y a esta fecha debería ir en "
                                            f"{numero(round(v.esperado))}%.",
                               boton="Ver qué falta", accion=A(tipo="ir", ruta=f"/obras/{v.codigo}"))))
        for p in problemas(v.codigo):
            lista.append((3, T(id=f"problema-{p.id}", tipo="problema", tono="respaldo",
                               titulo=f"{p.texto.rstrip('.')} en {v.corto}",
                               consecuencia=f"Lo avisó {p.quien} a las {base.local(p.creado_en):%H:%M}"
                                            + ("." if base.local(p.creado_en).date() == hoy
                                               else f", {cuando(base.local(p.creado_en).date())}."),
                               boton="Ya está resuelto", accion=A(tipo="resolver", problema=p.id))))
        for x in v.lotes.values():
            if x.estado == "bloqueado":
                lista.append((4, T(id=f"bloqueo-{v.codigo}-{x.lote}", tipo="bloqueo", tono="bloqueado",
                                   titulo=f"No se puede trabajar el {x.lote} en {v.corto}",
                                   consecuencia=x.motivo or "Está marcado como no disponible.",
                                   boton=f"Ver el {x.lote}",
                                   accion=A(tipo="ir", ruta=f"/obras/{v.codigo}?depto={x.lote}"))))
    for b in boletas(tel):
        comercio, monto = b["razon_social"] or "un comercio sin identificar", pesos(b["monto_total"] or 0)
        if b["repetida_de"]:
            lista.append((5, T(id=f"gasto-{b['id']}", tipo="gasto", tono="respaldo",
                               titulo=f"La boleta de {comercio} está repetida",
                               consecuencia=f"Son {monto} que no se suman dos veces.", boton="Ver la boleta",
                               accion=A(tipo="ir", ruta="/gastos"))))
        elif not b["obra"]:
            lista.append((5, T(id=f"gasto-{b['id']}", tipo="gasto", tono="respaldo",
                               titulo=f"Falta decir de qué obra es la boleta de {comercio}",
                               consecuencia=f"Son {monto} sin cargar a ninguna obra.", boton="Elegir la obra",
                               accion=A(tipo="ir", ruta="/gastos"))))
    return [t for _, t in sorted(lista, key=lambda x: x[0])]


def avisos(tel: str) -> list[m.Aviso]:
    with db.conexion() as con:
        filas = con.execute("""SELECT * FROM conversaciones WHERE telefono=? AND tipo='aviso'
                               ORDER BY creado_en DESC LIMIT 5""", (tel,)).fetchall()
    return [m.Aviso(id=f["id"], texto=f["texto"], creado_en=f["creado_en"]) for f in filas
            if base.local(f["creado_en"]).date() == base.hoy()]


def inicio(tel: str) -> m.Inicio:
    vistas = mis_obras(tel)
    vistas.sort(key=lambda v: v.codigo != "boldos")  # la obra de la demo primero; el resto por código
    return m.Inicio(
        dueno=nombre(tel), hoy=base.hoy(), listo=sum(v.listo for v in vistas),
        trabado=sum(v.trabado for v in vistas), esperando_pago=sum(v.esperando for v in vistas),
        pagado=sum(v.pagado for v in vistas), tareas=tareas(tel, vistas), avisos=avisos(tel),
        actividad=[m.ActividadObra(codigo=v.codigo, obra=v.corto, **_actividad(nombres(), r)) for v, r in sorted(
            ((v, r) for v in vistas for r in reportes(v.codigo)[:8]), key=lambda x: x[1]["recibido"], reverse=True)[:8]],
        obras=[m.ObraBreve(
            codigo=v.codigo, nombre=v.nombre, avance_pct=v.avance, esperado_pct=v.esperado, plazo=v.plazo,
            termino=v.termino, fecha_corte=v.fecha_corte, listo=v.listo,
            departamentos=[m.Casilla(lote=x.lote, piso=x.piso, estado=x.estado, pct=x.pct)
                           for x in v.lotes.values()]) for v in vistas])
