"""Panel del dueño: ganchos que usa el bot. Un error aquí se registra y nunca bota al bot."""
import asyncio
import logging

log = logging.getLogger("panel")


def es_demo(telefono: str) -> bool:
    return telefono.startswith("000")


def iniciar():
    try:
        from . import base, demo, vigia
        base.iniciar()
        demo.iniciar()
        vigia.arrancar()
    except Exception:
        log.exception("El panel no pudo iniciar")


def montar(app):
    from . import api
    app.include_router(api.api)
    app.include_router(api.paginas)


def registrar_entrada(con, msg: dict):
    try:
        from . import base
        base.anotar_entrada(con, msg)
    except Exception:
        log.exception("No se pudo registrar la entrada %s", msg.get("id"))


def registrar_salida(telefono: str, texto: str) -> bool:
    """True si el teléfono es ficticio y no hay que llamar a Meta."""
    try:
        from . import base
        base.anotar_salida(telefono, texto)
    except Exception:
        log.exception("No se pudo registrar la salida")
    return es_demo(telefono)


def media_local(media_id: str) -> tuple[bytes, str]:
    from . import demo
    return demo.media(media_id)


async def responder(telefono: str, texto: str) -> str | None:
    """Responde una consulta. None si el teléfono no tiene obra."""
    try:
        from . import consultas
        return await consultas.responder(telefono, texto)
    except Exception:
        log.exception("No se pudo responder la consulta")
        return None


async def guardar_evidencia(telefono: str, msg_id: str, archivo: str, texto: str) -> str:
    """Foto de avance ya guardada en disco. Devuelve la respuesta para el maestro.

    No valida el respaldo: queda esperando que el dueño la revise.
    """
    from . import acciones
    try:
        return await asyncio.to_thread(acciones.guardar_evidencia, telefono, msg_id, archivo, texto)
    except Exception:
        log.exception("No se pudo guardar la evidencia %s", msg_id)
        return "Recibí la foto, pero no pude guardarla. Mándamela de nuevo, por favor."
