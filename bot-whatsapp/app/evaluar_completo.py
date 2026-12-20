"""Recorre el sistema completo con cada mensaje y mira qué cambió de verdad. No envía nada por WhatsApp.

    python -m app.evaluar_completo evaluacion/mensajes_ajuste.json [salida.json]

Cada mensaje parte de una copia limpia de la obra de ejemplo y pasa por el mismo código que uno real: clasificar,
leer, revisar, validar y anotar. Se compara lo que quedó en la base (avance, imprevistos, gastos) con lo esperado, y si
Katena preguntó. Usa la clave de Claude: son entre uno y tres llamados por mensaje.

Un caso trae `t` (el mensaje), `antes` (mensajes previos), `a` (avances que deben quedar), `i` (imprevisto o problema que
debe quedar; `i?` si da lo mismo), `cierra`, `gasto` y `p` (si debe preguntar; null si da lo mismo).
"""
import asyncio
import json
import logging
import multiprocessing
import os
import shutil
import sys
import tempfile
import time
from collections import Counter, defaultdict

from . import config, db
from .panel import base, sembrar

PROCESOS = 3


def _foto() -> dict:
    with db.conexion() as con:
        f = lambda q: [tuple(x) for x in con.execute(q)]  # noqa: E731
        return {"lotes": dict(f("SELECT lote, porcentaje FROM lotes WHERE obra='boldos'")),
                "imprevistos": set(f("SELECT tipo FROM imprevistos WHERE obra='boldos' AND id>1 AND (hasta IS NULL OR hasta>=date('now','-1 day'))")),
                "problemas": {x[0] for x in f("SELECT id FROM problemas WHERE obra='boldos' AND resuelto_en IS NULL")},
                "gastos": {x[0]: x[1] for x in f("SELECT id, monto_total FROM boletas WHERE es_documento_valido=1 AND anulada=0")}}


async def _mandar(n: int, texto: str) -> list[str]:
    """Como si llegara por WhatsApp. Devuelve lo que Katena le contestó al maestro."""
    from . import main, panel, terreno
    msg = {"id": f"sim-eval-{n}", "from": sembrar.LUIS, "type": "text", "text": {"body": texto}}
    with db.conexion() as con:
        desde = con.execute("SELECT coalesce(max(rowid), 0) FROM conversaciones").fetchone()[0]
        db.marcar_visto(con, msg["id"])
        terreno.encolar(con, msg)
        panel.registrar_entrada(con, msg)
    await main.procesar_mensaje(msg, None)
    with db.conexion() as con:
        return [f[0] for f in con.execute("SELECT texto FROM conversaciones WHERE rowid>? AND direccion='salida' AND telefono=?",
                                          (desde, sembrar.LUIS))]


def _evaluar(trabajo) -> dict:
    n, c, plantilla = trabajo
    logging.disable(logging.CRITICAL)
    with tempfile.TemporaryDirectory() as d:
        config.DB_PATH, config.ARCHIVOS_DIR, config.NUMEROS_PERMITIDOS = f"{d}/e.db", d, set()
        shutil.copy(plantilla, config.DB_PATH)
        inicio = _foto()

        async def todo():
            for k, t in enumerate(c.get("antes", [])):
                await _mandar(k, t)
            medio, t0 = _foto(), time.time()
            return medio, await _mandar(99, c["t"]), time.time() - t0

        medio, dijo, seg = asyncio.run(todo())
        fin = _foto()
    avances = {x: p for x, p in fin["lotes"].items() if p != inicio["lotes"][x]}
    nuevos = {t for t, in fin["imprevistos"] - (medio["imprevistos"] if c.get("antes") else inicio["imprevistos"])}
    problema = bool(nuevos or fin["problemas"] - medio["problemas"])
    gastos = [v for k, v in fin["gastos"].items() if k not in inicio["gastos"]]
    pregunto = any("¿" in x for x in dijo)
    mal, grave = [], False
    if avances != c["a"]:
        mal.append(f"avance {avances}")
        grave = any(avances.get(x) != c["a"].get(x) for x in avances)  # anotó algo falso; no anotar nada no es grave
    if gastos != ([c["gasto"]] if "gasto" in c else []):
        mal.append(f"gastos {gastos}")
        grave |= bool(gastos)
    if "i" in c and not problema:
        mal.append("no anotó el problema")
    if "i" not in c and "i?" not in c and not c["p"] and (nuevos or (problema and c["cat"] != "no_gasto")):
        mal.append(f"problema de más {sorted(nuevos)}")
        grave |= bool(nuevos)
    if "i" in c and nuevos and c["i"] not in nuevos:
        mal.append(f"imprevisto {sorted(nuevos)}")
    if c.get("cierra") and (fin["imprevistos"] & medio["imprevistos"] or not medio["imprevistos"]):
        mal.append("no cerró el problema")
    if c["p"] is True and not pregunto:
        mal.append("no preguntó")
    de_mas = c["p"] is False and pregunto
    if de_mas:
        mal.append("preguntó de más")
    return {"n": n, "cat": c["cat"], "t": c["t"], "bien": not mal, "grave": grave, "de_mas": de_mas, "mal": mal, "seg": round(seg, 1),
            "dijo": " / ".join(dijo)[:400]}


def main():
    casos = json.load(open(sys.argv[1], encoding="utf-8"))
    with tempfile.TemporaryDirectory() as d:
        config.DB_PATH = plantilla = os.path.join(d, "p.db")
        db.iniciar()
        base.iniciar()
        os.environ.pop("DEMO_EQUIPO", None)
        sembrar.sembrar(sembrar.JUAN, sembrar.LUIS)
        with multiprocessing.get_context("spawn").Pool(PROCESOS) as pool:
            r = pool.map(_evaluar, [(n, c, plantilla) for n, c in enumerate(casos, 1)], chunksize=1)
    for x in r:
        if not x["bien"]:
            print(f"✗ {x['cat']} · {x['t']} → {'; '.join(x['mal'])} · {x['dijo'][:140]!r}")
    por = defaultdict(Counter)
    for x in r:
        por[x["cat"]][x["bien"]] += 1
    print(" · ".join(f"{k} {v[True]}/{sum(v.values())}" for k, v in por.items()))
    n, seg = len(r), sorted(x["seg"] for x in r)
    claros = sum(c["p"] is False for c in casos)
    print(f"ACIERTOS {sum(x['bien'] for x in r)}/{n} · DATOS FALSOS ANOTADOS {sum(x['grave'] for x in r)} · "
          f"PREGUNTAS INNECESARIAS {sum(x['de_mas'] for x in r)}/{claros} · mediana {seg[n // 2]} s, peor {seg[-1]} s")
    if len(sys.argv) > 2:
        json.dump(r, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
