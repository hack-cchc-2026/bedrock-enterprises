"""Datos ficticios de la demo. Uso, desde bot-whatsapp:

    python -m app.panel.sembrar [--jefe 569XXXXXXXX] [--maestro 569XXXXXXXX]

Volver a correrlo reinicia solo las obras de ejemplo.
"""
import argparse
import json
import os
import re
from datetime import timedelta
from pathlib import Path

from .. import db, obras
from . import base, contrato, datos, estimacion

JUAN, LUIS = "00000000001", "00000000002"
PERSONAS = {
    JUAN: ("Juan González", "Dueño"), LUIS: ("Luis Soto", "Maestro ceramista"),
    "00000000003": ("Marco Fuentes", "Ayudante"), "00000000004": ("Pedro Araya", "Maestro ceramista"),
    "00000000005": ("Héctor Rojas", "Maestro ceramista"), "00000000006": ("Camila Vera", "Ayudante"),
    "00000000007": ("Jorge Pino", "Ayudante"), "00000000008": ("Rosa Muñoz", "Ceramista"),
    "00000000009": ("Iván Lagos", "Bodega y compras"),
}
EQUIPO = {"boldos": ["00000000003", "00000000008", "00000000009"], "aromos": ["00000000006", "00000000009"],
          "central": ["00000000007", "00000000009"]}
# descripción, constructora, inicio, término, corte (días desde hoy)
FICHAS = {
    "boldos": ("Cerámica de baños, 12 departamentos en 3 pisos", "Constructora Andes Norte", -15, 15, 1),
    "aromos": ("Cerámica de baños y cocinas, 12 departamentos en 4 pisos", "Constructora Valle Alto", -28, 12, 6),
    "central": ("Cerámica de baños, 10 departamentos en 5 pisos", "Constructora Plaza Sur", -34, 6, 0),
}
OTRAS = json.loads("""[{"codigo":"aromos","nombre":"Mirador Los Aromos","corte":"Corte 02","responsable":"00000000001","maestros":["00000000004"],"precio_m2":8000,"devolucion_pct":10,"retencion_pct":5,"saldo_anticipo":256000,"superficies":{"101":32,"102":32,"103":32,"201":32,"202":32,"203":32,"301":32,"302":32,"303":32,"401":32,"402":32,"403":32},"anteriores":["101","102"],"respaldados":["103","201"]},
{"codigo":"central","nombre":"Edificio Central","corte":"Corte 02","responsable":"00000000001","maestros":["00000000005"],"precio_m2":7800,"devolucion_pct":20,"retencion_pct":5,"saldo_anticipo":374400,"superficies":{"101":40,"102":40,"201":40,"202":40,"301":40,"302":40,"401":40,"402":40,"501":40,"502":40},"anteriores":["101","102","201","202"],"respaldados":["301","302","401","402"]}]""")
HISTORIA = json.loads((Path(__file__).parent / "demo_historia.json").read_text("utf-8"))
FOTOS = Path(__file__).parent / "demo_fotos"


def _planes():
    boldos = json.loads((Path(__file__).parents[2] / "ejemplos/boldos.json").read_text("utf-8"))
    return [boldos, *OTRAS]


def _borrar(con):
    """Solo las obras de ejemplo y los teléfonos 000."""
    codigos = list(FICHAS)
    marcas = ",".join("?" * len(codigos))
    mensajes = [f[0] for f in con.execute(f"SELECT mensaje FROM reportes WHERE obra IN ({marcas})", codigos)]
    con.executemany("DELETE FROM conversaciones WHERE id=?", [(x,) for x in mensajes])
    con.execute(f"DELETE FROM conversaciones WHERE tipo='pedir-foto' AND obra IN ({marcas})", codigos)
    con.execute(f"DELETE FROM cobro_historial WHERE cobro IN (SELECT id FROM cobros WHERE obra IN ({marcas}))", codigos)
    for tabla in ("imprevistos", "parametros_obra", "rendimientos", "contratos", "cobros", "gasto_obra", "problemas", "evidencias", "frentes", "ficha_obra", "reportes",
                  "lotes", "equipo", "obras"):
        con.execute(f"DELETE FROM {tabla} WHERE obra IN ({marcas})", codigos)
    con.execute("DELETE FROM gasto_obra WHERE boleta IN (SELECT id FROM boletas WHERE telefono LIKE '000%')")
    for tabla in ("boletas", "conversaciones", "reportes"):
        con.execute(f"DELETE FROM {tabla} WHERE telefono LIKE '000%'")
    for tabla in ("chat_pendiente", "chat_obra", "mensaje_obra", "deshacer", "propuestas", "avisos_detalle", "procesos"):
        con.execute(f"DELETE FROM {tabla}")
    con.execute("DELETE FROM mensajes_vistos WHERE wa_message_id LIKE 'sim-%'")
    for codigo in (*codigos, "todas"):
        con.execute("DELETE FROM avisos_enviados WHERE clave LIKE ?", (f"{codigo}:%",))


def _historia(con, plan, hace):
    """Los mensajes que llevaron la obra hasta donde está. Van directo a la bitácora, con su fecha."""
    va = {}
    for i, r in enumerate(x for x in HISTORIA["reportes"] if x["obra"] == plan.codigo):
        cuando, inc, incremento = hace(r["dias"], r["hora"]).isoformat(), r.get("problema", ""), 0
        for lote, pct in r["avances"].items():
            area = round(plan.superficies[lote] * 100)
            incremento += obras._instalado(area, pct) - obras._instalado(area, va.get(lote, 0))
            va[lote] = pct
        lectura = obras.Lectura(estado="claro", incidencia=inc, avances=[
            obras.Avance(departamento=x, porcentaje_acumulado=p) for x, p in r["avances"].items()])
        msg = f"demo-{plan.codigo}-{i}"
        con.execute("""INSERT INTO reportes (mensaje, telefono, recibido, original, obra, motivo, lectura, incremento)
                       VALUES (?, ?, ?, ?, ?, '', ?, ?)""",
                    (msg, r["quien"], cuando, r["texto"], plan.codigo, lectura.model_dump_json(), incremento))
        if inc:
            con.execute("""INSERT INTO problemas (obra, mensaje, texto, resuelto_en, resuelto_por)
                           VALUES (?, ?, ?, ?, ?)""", (plan.codigo, msg, inc, hace(r["resuelto"]).isoformat(), JUAN))
    con.executemany("UPDATE lotes SET porcentaje=? WHERE obra=? AND lote=? AND porcentaje<100",
                    [(p, plan.codigo, x) for x, p in va.items()])
    for r in (x for x in HISTORIA["respaldos"] if x["obra"] == plan.codigo):
        con.execute("UPDATE lotes SET respaldo=?, revisado_en=? WHERE obra=? AND lote=? AND respaldo IS NOT NULL",
                    (r["respaldo"], hace(r["dias"]).isoformat(), plan.codigo, r["lote"]))
        con.execute("INSERT INTO evidencias (mensaje, obra, lote, archivo, nota, creado_en) VALUES (NULL, ?, ?, ?, ?, ?)",
                    (plan.codigo, r["lote"], str(FOTOS / r["foto"]), f"{r['lote']} terminado",
                     hace(r["dias"], "12:40").isoformat()))


def sembrar(jefe: str | None = None, maestro: str | None = None):
    previo = json.loads(base.ajuste("demo") or "null")
    if previo:
        jefe, maestro = jefe or previo["jefe"], maestro or previo["maestro"]
    with db.conexion() as con:
        ajena = con.execute("SELECT obra FROM obras WHERE obra IN ('boldos', 'aromos', 'central')").fetchone()
        if ajena and not previo:
            raise RuntimeError(f"Ya existe una obra «{ajena[0]}» que no es de la demo. Usa otra base con DB_PATH.")
        _borrar(con)

    hoy, dia = base.hoy(), timedelta(1)

    def hace(dias, hora="17:20"):
        h, mi = hora.split(":")
        return base.ahora().replace(hour=int(h), minute=int(mi), second=0, microsecond=0) - dias * dia

    for datos_plan in _planes():
        if jefe:
            datos_plan["responsable"] = jefe
        if maestro and datos_plan["codigo"] == "boldos":
            datos_plan["maestros"] = [maestro]
        plan = obras.Plan.model_validate(datos_plan)
        obras.importar(plan)
        texto, constructora, inicio, termino, corte = FICHAS[plan.codigo]
        with db.conexion() as con:
            con.execute("INSERT INTO ficha_obra VALUES (?, ?, ?, ?, ?, ?)", (
                plan.codigo, texto, constructora, *[(hoy + n * dia).isoformat() for n in (inicio, termino, corte)]))
            con.executemany("INSERT OR IGNORE INTO equipo VALUES (?, ?, ?)", [
                (plan.codigo, JUAN, "responsable"), *([(plan.codigo, LUIS, "maestro")] if plan.codigo == "boldos" else []),
                *[(plan.codigo, t, "maestro") for t in EQUIPO[plan.codigo]]])
            bruto, devolucion, retencion, neto = datos.liquidar(
                round(sum(plan.superficies[x] for x in plan.anteriores) * 100), plan)
            pasos = HISTORIA["cobros"][plan.codigo]
            cobro = con.execute(
                """INSERT INTO cobros (obra, corte, estado, detalle, bruto, devolucion, retencion, neto)
                   VALUES (?, 'Corte 01', ?, ?, ?, ?, ?, ?)""",
                (plan.codigo, pasos[-1][0], json.dumps({"entra": sorted(plan.anteriores)}),
                 bruto, devolucion, retencion, neto)).lastrowid
            con.executemany("INSERT INTO cobro_historial VALUES (?, ?, ?, 'Juan González', ?, ?)", [
                (cobro, estado, nota, hace(dias).isoformat(), lote[0] if lote else None)
                for estado, dias, nota, *lote in pasos])
            _historia(con, plan, hace)
    with db.conexion() as con:
        con.execute("INSERT INTO frentes VALUES ('aromos', '203', 1, ?, ?)",
                    ("La constructora todavía no entrega el departamento.", hace(4).isoformat()))
        gente = [(t, *p) for t, p in PERSONAS.items()]
        gente += [(jefe, *PERSONAS[JUAN])] if jefe else []
        gente += [(maestro, *PERSONAS[LUIS])] if maestro else []
        con.executemany("INSERT OR REPLACE INTO personas VALUES (?, ?, ?)", gente)

    for i, b in enumerate(HISTORIA["boletas"], 1):
        fecha = hace(b["dias"], "13:20")
        id_boleta = db.guardar_boleta(f"demo-boleta-{i}", b["quien"], PERSONAS[b["quien"]][0], str(FOTOS / b["foto"]), {
            "es_documento_valido": True, "legible": True, "tipo_documento": "boleta_electronica",
            "rut_emisor": b["rut"], "razon_social": b["comercio"], "folio": b["folio"],
            "fecha_emision": fecha.date().isoformat(), "monto_total": b["total"], "categoria": b["categoria"],
            "items": b["items"], "observaciones": "Dato ficticio de la demo"})
        with db.conexion() as con:
            con.execute("UPDATE boletas SET recibido_en=? WHERE id=?",
                        (fecha.replace(tzinfo=None).isoformat(timespec="seconds"), id_boleta))
            if b["obra"]:
                con.execute("INSERT INTO gasto_obra VALUES (?, ?)", (id_boleta, b["obra"]))
    with db.conexion() as con:
        con.execute("DELETE FROM panel_ajustes WHERE clave='demo_paso'")
        con.execute("INSERT OR REPLACE INTO panel_ajustes VALUES ('demo', ?)",
                    (json.dumps({"jefe": jefe, "maestro": maestro}),))
    contrato.sembrar_demo()
    sumar_equipo()


def sumar_equipo():
    """Personas reales, sin borrar lo ya anotado. DEMO_EQUIPO=Nombre:569XXXXXXXX:obra, separadas por coma.

    obra es boldos, aromos o central. Con «jefe» solo le pone su nombre al dueño.
    """
    for x in os.getenv("DEMO_EQUIPO", "").split(","):
        nombre, tel, obra = ([c.strip() for c in x.split(":")] + ["", ""])[:3]
        tel, obra = re.sub(r"\D", "", tel), obra.lower() or "boldos"
        if not (nombre and tel and obra in (*FICHAS, "jefe")):
            continue
        with db.conexion() as con:
            con.execute("INSERT OR REPLACE INTO personas VALUES (?, ?, ?)",
                        (tel, nombre, "Dueño" if obra == "jefe" else "Maestro ceramista"))
            if obra != "jefe":  # un maestro en una sola obra: así no hay que escribir cuál es
                con.execute("DELETE FROM equipo WHERE telefono=? AND rol='maestro' AND obra IN (?, ?, ?)", (tel, *FICHAS))
                con.execute("INSERT INTO equipo VALUES (?, ?, 'maestro')", (obra, tel))
    # Lo que se espera de cada uno, ficticio. Lo que el dueño ya cambió no se toca
    with db.conexion() as con:
        con.execute("""INSERT OR IGNORE INTO rendimientos (obra, telefono, m2_dia)
                       SELECT obra, telefono, CASE WHEN oficio NOT LIKE '%eramista%' THEN 0 WHEN obra='central' THEN 14 ELSE 10 END
                       FROM equipo JOIN personas USING (telefono) WHERE rol='maestro' AND obra IN (?, ?, ?)""", tuple(FICHAS))
    estimacion.sembrar_demo()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jefe", help="teléfono real del dueño, sin +")
    p.add_argument("--maestro", help="teléfono real del maestro de Los Boldos, sin +")
    a = p.parse_args()
    db.iniciar()
    base.iniciar()
    sembrar(a.jefe, a.maestro)
    print("Demo lista: Parque Los Boldos, Mirador Los Aromos y Edificio Central. Todo es ficticio.")


if __name__ == "__main__":
    main()
