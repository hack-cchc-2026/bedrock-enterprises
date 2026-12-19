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


def es_consulta(texto: str) -> bool:
    from . import entrada
    return entrada.es_consulta(texto)


async def es_de_obra(telefono: str, msg_id: str, texto: str) -> bool:
    """Audio transcrito: True si es avance o consulta, False si es una compra dictada."""
    from . import entrada
    try:
        await asyncio.to_thread(entrada.transcrito, msg_id, texto)
        return await entrada.es_de_obra(telefono, texto)
    except Exception:
        log.exception("No se pudo clasificar el audio %s", msg_id)
        return False


def en_obra(telefono: str) -> bool:
    from . import entrada
    return bool(entrada.planes_de(telefono))


def foto_de_avance(telefono: str, texto: str | None) -> bool:
    from . import entrada
    return entrada.foto_de_avance(telefono, texto)


def trae_avance(telefono: str, texto: str | None) -> bool:
    from . import entrada
    return entrada.trae_avance(telefono, texto)


def anotar_boleta(telefono: str, id_boleta: int, texto: str | None) -> str:
    from . import entrada
    try:
        return entrada.anotar_boleta(telefono, id_boleta, texto)
    except Exception:
        log.exception("No se pudo asociar la boleta %s", id_boleta)
        return ""


def para_maestro(plan, motivo: str, lectura) -> str:
    from . import entrada
    return entrada.para_maestro(plan, motivo, lectura)


def para_dueno(plan, telefono: str, motivo: str, lectura) -> str | None:
    from . import entrada
    try:
        return entrada.para_dueno(plan, telefono, motivo, lectura)
    except Exception:
        log.exception("No se pudo redactar el aviso al dueño")
        return None


async def guardar_evidencia(telefono: str, msg_id: str, archivo: str, texto: str) -> str:
    """Foto de avance ya guardada en disco. Devuelve la respuesta para el maestro.

    No valida el respaldo: queda esperando que el dueño la revise.
    """
    from . import acciones
    try:
        respuesta = await asyncio.to_thread(acciones.guardar_evidencia, telefono, msg_id, archivo, texto)
    except Exception:
        log.exception("No se pudo guardar la evidencia %s", msg_id)
        return "Recibí la foto, pero no pude guardarla. Mándamela de nuevo, por favor."
    try:
        from .. import terreno, whatsapp
        from . import entrada
        aviso = await asyncio.to_thread(entrada.aviso_foto, msg_id, telefono)
        if aviso and terreno.permitido(aviso[0]):
            await whatsapp.enviar_texto(*aviso)
    except Exception:
        log.exception("No se pudo avisar que llegó la foto %s", msg_id)
    return respuesta
