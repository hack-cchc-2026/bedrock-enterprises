"""Datos ficticios de la demo. Uso, desde bot-whatsapp:

    python -m app.panel.sembrar [--jefe 569XXXXXXXX] [--maestro 569XXXXXXXX]

Volver a correrlo reinicia solo las obras de ejemplo.
"""
import argparse
import json
from datetime import timedelta
from pathlib import Path

from .. import db, obras
from . import base, datos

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
# obra, teléfono, lote, %, días atrás, mensaje
PARCIALES = [("aromos", "00000000004", "202", 80, 2, "El 202 va en 80%"),
             ("central", "00000000005", "501", 50, 1, "Dejamos el 501 a la mitad")]
# comercio, rut, folio, total, categoría, teléfono, obra, días atrás
BOLETAS = [
    ("Ferretería El Maestro (ejemplo)", "11.111.111-1", "10421", 86400, "materiales_herramientas", "00000000009", "boldos", 6),
    ("Cerámicas del Sur (ejemplo)", "22.222.222-2", "5530", 214900, "materiales_herramientas", "00000000009", "aromos", 5),
    ("Bencinera Ruta 5 (ejemplo)", "33.333.333-3", "78112", 35000, "combustible", "00000000005", "central", 4),
    ("Colación Doña Rosa (ejemplo)", "44.444.444-4", "902", 18600, "alimentacion", "00000000004", "aromos", 3),
    ("Ferretería El Maestro (ejemplo)", "11.111.111-1", "10421", 86400, "materiales_herramientas", "00000000003", "boldos", 2),
    ("Arriendo de Herramientas Norte (ejemplo)", "55.555.555-5", "3347", 42000, "materiales_herramientas", "00000000002", None, 1),
]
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
    con.execute(f"DELETE FROM cobro_historial WHERE cobro IN (SELECT id FROM cobros WHERE obra IN ({marcas}))", codigos)
    for tabla in ("cobros", "gasto_obra", "problemas", "evidencias", "frentes", "ficha_obra", "reportes",
                  "lotes", "equipo", "obras"):
        con.execute(f"DELETE FROM {tabla} WHERE obra IN ({marcas})", codigos)
    con.execute("DELETE FROM gasto_obra WHERE boleta IN (SELECT id FROM boletas WHERE telefono LIKE '000%')")
    for tabla in ("boletas", "conversaciones", "reportes"):
        con.execute(f"DELETE FROM {tabla} WHERE telefono LIKE '000%'")
    con.execute("DELETE FROM mensajes_vistos WHERE wa_message_id LIKE 'sim-%'")
    for codigo in (*codigos, "todas"):
        con.execute("DELETE FROM avisos_enviados WHERE clave LIKE ?", (f"{codigo}:%",))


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
    hace = lambda dias, hora=17: (base.ahora().replace(hour=hora, minute=20) - dias * dia)  # noqa: E731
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
            con.execute("UPDATE lotes SET respaldo='acta de recepción', revisado_en=? WHERE obra=? AND respaldo IS NOT NULL",
                        (hace(3).isoformat(), plan.codigo))
            bruto, devolucion, retencion, neto = datos.liquidar(
                round(sum(plan.superficies[x] for x in plan.anteriores) * 100), plan)
            cobro = con.execute(
                """INSERT INTO cobros (obra, corte, estado, detalle, bruto, devolucion, retencion, neto)
                   VALUES (?, 'Corte 01', 'pagado', ?, ?, ?, ?, ?)""",
                (plan.codigo, json.dumps({"entra": sorted(plan.anteriores)}), bruto, devolucion, retencion, neto)).lastrowid
            con.execute("INSERT INTO cobro_historial VALUES (?, 'pagado', 'Dato de ejemplo', 'Juan González', ?, NULL)",
                        (cobro, hace(8).isoformat()))
    with db.conexion() as con:
        con.execute("INSERT INTO frentes VALUES ('aromos', '203', 1, ?, ?)",
                    ("La constructora todavía no entrega el departamento.", hace(4).isoformat()))
        gente = [(t, *p) for t, p in PERSONAS.items()]
        gente += [(jefe, *PERSONAS[JUAN])] if jefe else []
        gente += [(maestro, *PERSONAS[LUIS])] if maestro else []
        con.executemany("INSERT OR REPLACE INTO personas VALUES (?, ?, ?)", gente)

    for codigo, tel, lote, pct, dias, texto in PARCIALES:
        msg = {"id": f"demo-{codigo}-{lote}", "from": tel, "type": "text", "text": {"body": texto}}
        with db.conexion() as con:
            obras.recibir(con, msg["id"], tel, texto)
            base.anotar_entrada(con, msg)
        obras.aplicar(msg["id"], obras.Lectura(estado="claro", incidencia="", avances=[
            obras.Avance(departamento=lote, porcentaje_acumulado=pct)]))
        with db.conexion() as con:
            con.execute("UPDATE reportes SET recibido=? WHERE mensaje=?", (hace(dias).isoformat(), msg["id"]))
            con.execute("UPDATE conversaciones SET creado_en=? WHERE id=?", (hace(dias).isoformat(), msg["id"]))

    for i, (comercio, rut, folio, total, categoria, tel, codigo, dias) in enumerate(BOLETAS, 1):
        foto = FOTOS / f"boleta{i}.png"
        fecha = hace(dias, 13)
        id_boleta = db.guardar_boleta(f"demo-boleta-{i}", tel, PERSONAS[tel][0], str(foto) if foto.exists() else None, {
            "es_documento_valido": True, "legible": True, "tipo_documento": "boleta_electronica",
            "rut_emisor": rut, "razon_social": comercio, "folio": folio, "fecha_emision": fecha.date().isoformat(),
            "monto_total": total, "categoria": categoria, "observaciones": "Dato ficticio de la demo"})
        with db.conexion() as con:
            con.execute("UPDATE boletas SET recibido_en=? WHERE id=?",
                        (fecha.replace(tzinfo=None).isoformat(timespec="seconds"), id_boleta))
            if codigo:
                con.execute("INSERT INTO gasto_obra VALUES (?, ?)", (id_boleta, codigo))
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO panel_ajustes VALUES ('demo', ?)",
                    (json.dumps({"jefe": jefe, "maestro": maestro}),))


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
