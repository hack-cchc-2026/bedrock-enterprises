"""Un día de obra, paso a paso, sobre la demo. Uso, desde bot-whatsapp y con el servidor andando:

    .venv/bin/python -m app.panel.simular              # Enter avanza al paso siguiente
    .venv/bin/python -m app.panel.simular --auto 6     # avanza solo cada 6 segundos

Cada mensaje entra por el mismo camino que uno real de WhatsApp. El guion está en demo_dia.json.
"""
import argparse
import asyncio
import json
import logging
import os
from pathlib import Path

CARPETA = Path(__file__).parent


def pasos() -> list[dict]:
    return json.loads((CARPETA / "demo_dia.json").read_text("utf-8"))


def paso_actual() -> int:
    """Cuántos pasos del día van hechos. Lo comparten la pantalla de demo y la terminal."""
    from . import base
    return int(base.ajuste("demo_paso") or 0)


def guardar_paso(n: int):
    from .. import db
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO panel_ajustes VALUES ('demo_paso', ?)", (str(n),))


async def avanzar() -> bool:
    n, lista = paso_actual(), pasos()
    if n >= len(lista):
        return False
    guardar_paso(n + 1)  # antes de ejecutar: dos clics seguidos no repiten el paso
    await ejecutar(lista[n])
    return True


async def _accion(p: dict) -> str:
    from . import acciones, datos
    from . import modelos as m
    tel, obra = p["quien"], p["obra"]
    if p["accion"] == "resolver":
        problema = next((x for x in datos.problemas(obra) if p["busca"] in x.texto.lower()), None)
        return acciones.resolver(tel, problema.id, True).mensaje if problema else "Ya estaba resuelto."
    if p["accion"] == "respaldo":
        return acciones.respaldo(tel, obra, p["lote"], m.RespaldoEntrada(tipo="foto")).mensaje
    if p["accion"] == "aprobar":
        return acciones.aprobar(tel, obra, datos.cobro(tel, obra).neto).mensaje
    if p["accion"] == "presentar":
        return acciones.estado_cobro(tel, datos.cobro(tel, obra).id, m.EstadoEntrada(estado="presentado")).mensaje
    raise ValueError(p["accion"])


async def ejecutar(p: dict) -> list[tuple[str, str]]:
    """Hace un paso y devuelve lo que respondió Catena: (a quién, texto)."""
    from .. import db
    from . import datos, demo, vigia
    with db.conexion() as con:
        desde = con.execute("SELECT coalesce(max(rowid), 0) FROM conversaciones").fetchone()[0]
    if p["via"] == "panel":
        return [("Panel", await _accion(p))]
    if p["via"] == "cierre":
        await vigia.avisar(p["quien"], vigia.texto_cierre(p["quien"]))
    else:
        extra = {k: p[k] for k in ("lectura", "boleta") if k in p}
        if p["via"] == "audio":
            args = ("", b"OggS", "audio/ogg")
            extra["dictado"] = p["texto"]
        elif p["via"] in ("foto", "boleta"):
            archivo = CARPETA / "demo_fotos" / p["archivo"]
            args = (p["texto"], archivo.read_bytes(), "image/png" if archivo.suffix == ".png" else "image/jpeg")
        else:
            args = (p["texto"],)
        demo.guion.set(extra)
        await demo._procesar(*demo.recibir(p["quien"], *args))
        demo.guion.set({})
    with db.conexion() as con:
        filas = con.execute("""SELECT telefono, texto FROM conversaciones WHERE rowid>? AND direccion='salida'
                               ORDER BY rowid""", (desde,)).fetchall()
    return [(datos.nombre(f["telefono"]), f["texto"]) for f in filas]


async def _correr(a):
    from .. import db
    from . import base, consultas, demo, sembrar
    db.iniciar()
    base.iniciar()
    demo.iniciar()
    jefe = json.loads(base.ajuste("demo") or "{}").get("jefe")
    if jefe:
        print(f"Ojo: la demo tiene un dueño real (termina en {jefe[-4:]}). Los avisos le llegan a su WhatsApp.")
    if a.desde == 1:
        demo.reiniciar()
    print("Lee los mensajes:", "Claude" if consultas.con_clave() else "el guion, porque no hay clave de Claude", "\n")
    lista = pasos()
    for n, p in enumerate(lista, 1):
        if n < a.desde:
            continue
        if a.auto is None:
            if input(f"[{n}/{len(lista)}] Enter para seguir, s para salir: ").strip().lower() == "s":
                return
        medio = {"audio": " (audio)", "foto": " (foto)", "boleta": " (foto de boleta)", "panel": " (panel)"}.get(p["via"], "")
        quien = "Catena" if p["via"] == "cierre" else sembrar.PERSONAS[p["quien"]][0]
        print(f"\n{p['hora']}  {quien}{medio}: {p['texto']}")
        guardar_paso(n)
        for a_quien, texto in await ejecutar(p):
            print(f"       → {a_quien}: " + texto.replace("\n", "\n         "))
        print(f"       Mira: {p['muestra']}\n       Idea: {p['idea']}\n")
        if a.auto is not None and n < len(lista):
            await asyncio.sleep(a.auto)
    print("Fin del día. Para repetirlo, corre el mismo comando.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--auto", type=float, metavar="SEGUNDOS", help="avanza solo, sin esperar Enter")
    p.add_argument("--desde", type=int, default=1, metavar="PASO", help="sigue desde ese paso, sin reiniciar")
    a = p.parse_args()
    os.environ["MODO_DEMO"] = "1"
    logging.basicConfig(level=logging.ERROR)
    try:
        asyncio.run(_correr(a))
    except (KeyboardInterrupt, EOFError):
        print("\nSimulación detenida.")


if __name__ == "__main__":
    main()
