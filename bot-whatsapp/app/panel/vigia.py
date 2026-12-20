"""Avisa al dueño sin que pregunte. Cada aviso sale una sola vez y siempre queda en el panel."""
import asyncio
import logging
import os
from datetime import timedelta

from .. import db, terreno, whatsapp
from . import base, consultas, datos, es_demo, estimacion
from .base import cuando, numero, pesos

log = logging.getLogger("panel")
_tarea = None


def arrancar():
    global _tarea  # asyncio solo guarda referencias débiles a las tareas
    _tarea = asyncio.get_running_loop().create_task(_vigilar())


async def _vigilar():
    while True:
        await asyncio.sleep(60)
        try:
            await revisar()
            if base.ahora().minute % 5 == 0 and 8 <= base.ahora().hour < 22:
                await terreno.reintentar()
        except Exception:
            log.exception("Falló la revisión del vigía")


def duenos() -> list[str]:
    with db.conexion() as con:
        return [f[0] for f in con.execute("SELECT DISTINCT telefono FROM equipo WHERE rol='responsable'")]


def texto_cierre(tel: str) -> str:
    vistas = datos.mis_obras(tel)
    lineas = ["*Cierre del día*"]
    for v in vistas:
        hoy = [r for r in datos.reportes(v.codigo) if base.local(r["recibido"]).date() == base.hoy()]
        nuevos = sum(r["incremento"] or 0 for r in hoy) / 100
        lineas.append(f"{v.corto}: {numero(round(v.avance))}%" + (f", {numero(nuevos)} m² nuevos hoy." if nuevos > 0
                      else ", hoy sin avance anotado."))
    lineas.append(consultas._total(vistas))
    tareas = datos.tareas(tel, vistas)
    if tareas:
        lineas.append(f"Lo primero por resolver: {tareas[0].titulo}. {tareas[0].consecuencia}")
    return "\n".join(lineas)


def _atraso(v) -> str:
    e = estimacion.estimar(v)
    t = f"🔴 *Va atrasada*\nLleva {numero(round(v.avance))}% y a esta fecha debería ir en {numero(round(v.esperado))}%."
    if e.termino and e.desfase > 0:
        t += f"\nTermina el {estimacion.fecha(e.termino)}, {estimacion.n_dias(e.desfase)} tarde"
        t += f", con {estimacion.gana(e.dinero.utilidad)}." if e.dinero and e.dinero.utilidad < 0 else "."
    return t + "\n👉 Escribe *¿qué me conviene?* y te digo qué hacer."


def pendientes(tel: str) -> list[tuple[str, str]]:
    ahora, hoy, vistas, salida = base.ahora(), base.hoy(), datos.mis_obras(tel), []
    if not vistas or not 8 <= ahora.hour < 22:
        return []
    from . import canales
    for v in vistas:
        desde = len(salida)
        if v.plazo == "atrasada":
            salida.append((f"{v.codigo}:atraso:{tel}:{v.termino}",
                           _atraso(v)))
        if v.fecha_corte - hoy == timedelta(1):
            salida.append((f"{v.codigo}:corte:{tel}:{v.fecha_corte}",
                           consultas._falta(v, True) + f"\nListo para cobrar: {pesos(v.listo)}."))
        if len(vistas) > 1:
            salida[desde:] = [(clave, f"{canales.titulo(v)}\n{texto}") for clave, texto in salida[desde:]]
    if ahora.hour >= 17:
        trabas = [f"{v.corto}, {x.lote}: {x.motivo or 'no se puede trabajar.'}"
                  for v in vistas for x in v.lotes.values() if x.estado == "bloqueado"]
        if trabas and (hoy + timedelta(1)).weekday() < 5:
            salida.append((f"todas:trabas:{tel}:{hoy}", "*Mañana no se puede trabajar en:*\n" + "\n".join(trabas)))
    if ahora.hour >= 18:
        salida.append((f"todas:cierre:{tel}:{hoy}", texto_cierre(tel)))
    return salida


async def avisar(tel: str, texto: str):
    base.anotar_salida(tel, texto, "aviso")
    if not es_demo(tel) and os.getenv("VIGIA") == "1" and base.escribio_hace_poco(tel):
        await whatsapp.enviar_texto(tel, texto)


async def revisar():
    for tel in await asyncio.to_thread(duenos):
        for clave, texto in await asyncio.to_thread(pendientes, tel):
            with db.conexion() as con:
                nuevo = con.execute("INSERT OR IGNORE INTO avisos_enviados VALUES (?, ?)",
                                    (clave, base.utc())).rowcount
            if nuevo:
                await avisar(tel, texto)
