"""Mide cuántos mensajes de obra entiende bien la IA, y si pregunta cuando hace falta. No guarda ni envía nada. Uso, desde bot-whatsapp:

    python -m app.evaluar          (lo que entiende)
    python -m app.evaluar dudas    (cuándo pregunta y qué)

Necesita la obra de ejemplo cargada y la clave de Claude. Cada mensaje es un llamado.
"""
import asyncio
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from . import obras, terreno
from .panel import base, imprevistos, revalidar, sembrar

CASOS = json.loads((Path(__file__).parent / "evaluar_mensajes.json").read_text("utf-8"))


def _miercoles() -> date:
    hoy = base.hoy()
    return hoy + timedelta((2 - hoy.weekday()) % 7 or 7)


def errores(c: dict, r: obras.Lectura) -> list[str]:
    mal, imp = [], r.imprevistos
    if "estado" in c and r.estado != c["estado"]:
        mal.append(f"estado {r.estado}")
    if "a" in c and {a.departamento: a.porcentaje_acumulado for a in r.avances} != c["a"]:
        mal.append(f"avances {[(a.departamento, a.porcentaje_acumulado) for a in r.avances]}")
    if "i" not in c:
        return mal + ([f"sobra {[x.tipo for x in imp]}"] if imp else [])
    if [x.tipo for x in imp] != c["i"]:
        return mal + [f"imprevistos {[x.tipo for x in imp]}"]
    if not imp:
        return mal
    x = imp[0]
    hoy = base.hoy()
    if r.estado != "claro":
        mal.append(f"estado {r.estado}")
    if (x.accion == "cerrar") != bool(c.get("cerrar")):
        mal.append(x.accion)
    if "d" in c and sorted(x.departamentos) != c["d"]:
        mal.append(f"zona {x.departamentos}")
    if "persona" in c and c["persona"] not in imprevistos._limpio(x.persona):
        mal.append(f"persona {x.persona}")
    if "detiene" in c and x.detiene != c["detiene"]:
        mal.append(f"detiene {x.detiene}")
    if "m2" in c and x.m2 != c["m2"]:
        mal.append(f"m2 {x.m2}")
    if c.get("desde") == "+1" and x.desde != (hoy + timedelta(1)).isoformat():
        mal.append(f"desde {x.desde}")
    if c.get("hasta") == "mie-1" and x.hasta != (_miercoles() - timedelta(1)).isoformat():
        mal.append(f"hasta {x.hasta}")
    return mal


async def medir() -> tuple[int, int]:
    plan = next(p for p in obras.asignaciones(sembrar.JUAN, "responsable") if p.codigo == "boldos")
    quien, cupo = sorted(plan.maestros)[0], asyncio.Semaphore(5)

    async def uno(c):
        async with cupo:
            try:
                return errores(c, await terreno.interpretar(c["t"], plan, imprevistos.contexto(plan, quien)))
            except Exception as e:
                return [f"falló: {type(e).__name__}"]

    resultados = await asyncio.gather(*map(uno, CASOS))
    for c, mal in zip(CASOS, resultados):
        if mal:
            print(f"✗ {c['t']}  →  {'; '.join(mal)}")
    bien = sum(not x for x in resultados)
    print(f"{bien} de {len(CASOS)} mensajes bien entendidos")
    return bien, len(CASOS)


async def dudas() -> tuple[int, int]:
    casos = json.loads((Path(__file__).parent / "evaluar_dudas.json").read_text("utf-8"))
    plan = next(p for p in obras.asignaciones(sembrar.JUAN, "responsable") if p.codigo == "boldos")
    quien, cupo, bien = sorted(plan.maestros)[0], asyncio.Semaphore(5), 0

    async def uno(c):
        async with cupo:
            lectura = await terreno.interpretar(c["t"], plan, imprevistos.contexto(plan, quien))
            return await revalidar.revisar(plan, quien, c["t"], lectura)

    for c, d in zip(casos, await asyncio.gather(*map(uno, casos))):
        ok = d is not None and (d.decision != "anotar") == c["p"]
        bien += ok
        print("✓" if ok else "✗", c["t"], "→", f"{d.decision}. {d.pregunta or d.por_que} {[('PEOR: ' if x.peor else '') + x.texto for x in d.opciones] or ''}" if d else "sin revisión")
    print(f"{bien} de {len(casos)} decisiones como se esperaba")
    return bien, len(casos)


if __name__ == "__main__":
    asyncio.run(dudas() if "dudas" in sys.argv else medir())
