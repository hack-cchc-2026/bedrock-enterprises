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


def menu(telefono: str, texto: str) -> dict | None:
    """El dueño escribió «obras» o el nombre de una. None si es otra cosa."""
    from . import canales
    try:
        return canales.comando(telefono, texto)
    except Exception:
        log.exception("No se pudo armar el menú de obras")
        return None


async def toco(telefono: str, id_: str) -> dict | None:
    from . import canales
    try:
        if id_.startswith("avisar:"):
            return await canales.avisar(telefono, id_)
        return await asyncio.to_thread(canales.toco, telefono, id_)
    except Exception:
        log.exception("No se pudo atender el botón")
        return None


async def enviar_al_dueno(plan, texto: str, cambio: dict | None = None):
    """Con el color y el nombre de la obra, y botones para verla o anular el cambio."""
    from .. import whatsapp
    from . import canales
    wamid = await whatsapp.enviar_opciones(plan.responsable, canales.con_titulo(plan, texto),
                                           botones=canales.opciones_aviso(plan, (cambio or {}).get("id"),
                                                                          (cambio or {}).get("propuesta")))
    if isinstance(wamid, str) and wamid:
        canales.recordar_mensaje(wamid, plan.codigo)


async def responder(telefono: str, texto: str, cita: str | None = None) -> str | None:
    """Responde una consulta. None si el teléfono no tiene obra."""
    try:
        from . import consultas
        return await consultas.responder(telefono, texto, cita)
    except Exception:
        log.exception("No se pudo responder la consulta")
        return None


def es_consulta(texto: str) -> bool:
    from . import entrada
    return entrada.es_consulta(texto)


async def clase(telefono: str, msg_id: str, texto: str, escrito=False) -> str:
    """«compra», «obra» o «ambas»."""
    from . import entrada
    try:
        if not escrito:
            await asyncio.to_thread(entrada.transcrito, msg_id, texto)
        return await entrada.clase(telefono, texto, escrito)
    except Exception:
        log.exception("No se pudo clasificar el mensaje %s", msg_id)
        return "obra" if escrito else "compra"


def nombre(telefono: str) -> str:
    from . import datos
    try:
        return datos.nombre(telefono)
    except Exception:
        return "Un maestro"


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


def contexto(plan, telefono: str) -> str:
    """Fechas, pisos, cuadrilla y pregunta pendiente, para que la IA entienda el mensaje."""
    from . import imprevistos
    try:
        return imprevistos.contexto(plan, telefono)
    except Exception:
        log.exception("No se pudo armar el contexto")
        return ""


def anotar_imprevistos(plan, telefono: str, msg_id: str, texto: str, lectura) -> dict | None:
    """Mueve la estimación. Si falla, el avance del mismo mensaje ya quedó anotado."""
    if not lectura or not lectura.imprevistos:
        return None
    from . import imprevistos
    try:
        r = imprevistos.registrar(plan, telefono, msg_id, lectura.imprevistos, texto)
        if r and r["deshacer"]:
            r["id"] = imprevistos.guardar_deshacer(plan.responsable, plan.codigo, r["deshacer"])
        return r
    except Exception:
        log.exception("No se pudieron anotar los imprevistos de %s", msg_id)
        return None


def falta_la_foto(codigo: str, lote: str, referencia: str) -> bool:
    """«validar boldos 202 foto» por WhatsApp, sin que haya llegado ninguna."""
    from . import acciones
    try:
        return referencia.strip().lower().startswith("foto") and not acciones.hay_foto(codigo, lote)
    except Exception:
        log.exception("No se pudo buscar la foto")
        return False


def anotar_paso(que: str, *a, **k):
    """Deja registro de un paso para mostrarlo en vivo. Nunca interrumpe el mensaje."""
    from . import proceso as p
    try:
        return getattr(p, que)(*a, **k)
    except Exception:
        log.exception("No se pudo anotar el proceso")
        return None


def solo_falta_fecha(pregunta: str | None) -> bool:
    from . import imprevistos
    return pregunta in imprevistos.HASTA_CUANDO.values()


def dicho_antes(plan, telefono: str) -> str:
    """Lo que ya había contado, si Katena le hizo una pregunta que sigue abierta."""
    from . import revalidar
    try:
        return (revalidar.conversacion(telefono, plan.codigo) or {}).get("texto", "")
    except Exception:
        log.exception("No se pudo leer la conversación")
        return ""


async def segunda_mirada(plan, telefono: str, texto: str, lectura, objecion: str):
    """(decisión de la IA o None, si ya se le preguntó demasiado)."""
    from . import revalidar as r
    try:
        return await r.revisar(plan, telefono, texto, lectura, objecion), r.agotado(plan, telefono)
    except Exception:
        log.exception("No se pudo revalidar el mensaje")
        return None, False


def pedir_fotos(plan, telefono: str, msg_id: str, lectura) -> str:
    from . import entrada
    try:
        return entrada.pedir_fotos(plan, telefono, msg_id, lectura) if lectura else ""
    except Exception:
        log.exception("No se pudo pedir la foto")
        return ""


def opciones_de(pregunta, decision) -> list:
    from . import revalidar
    return revalidar.opciones_de(pregunta, decision)


def con_opciones(pregunta: str, opciones: list) -> str:
    from . import revalidar
    return revalidar.con_opciones(pregunta, opciones)


def opcion_elegida(plan, telefono: str, texto: str) -> str:
    from . import revalidar
    try:
        return revalidar.elegida(plan, telefono, texto)
    except Exception:
        log.exception("No se pudo leer la opción elegida")
        return ""


def recordar_pregunta(plan, telefono: str, texto: str, lectura, pregunta, sigue_la_anterior=False, opciones=()):
    from . import revalidar
    try:
        revalidar.recordar(plan, telefono, texto, lectura, pregunta, sigue_la_anterior, opciones)
    except Exception:
        log.exception("No se pudo guardar la pregunta")


def anular_imprevisto(telefono: str) -> str | None:
    from . import imprevistos
    try:
        return imprevistos.anular(telefono)
    except Exception:
        log.exception("No se pudo anular el imprevisto")
        return None


def no_es_reporte(msg_id: str):
    """Era solo una compra: el mensaje no queda esperando como reporte de avance."""
    from .. import obras
    try:
        if obras.pendiente(msg_id):
            obras.aplicar(msg_id, obras.Lectura(estado="otro", avances=[], incidencia=""))
    except Exception:
        log.exception("No se pudo cerrar el reporte %s", msg_id)


def foto_pendiente(telefono: str, msg_id: str, texto: str) -> str | None:
    """El número que faltaba para una foto que ya llegó."""
    from .. import obras
    from . import imprevistos
    try:
        respuesta = imprevistos.foto_pendiente(telefono, texto)
        if respuesta and obras.pendiente(msg_id):  # no es un reporte de avance
            obras.aplicar(msg_id, obras.Lectura(estado="otro", avances=[], incidencia=""))
        return respuesta
    except Exception:
        log.exception("No se pudo completar la foto")
        return None


def para_maestro(plan, motivo: str, lectura, cambio=None) -> str:
    from . import entrada
    return entrada.para_maestro(plan, motivo, lectura, cambio)


def previo(plan) -> dict | None:
    from . import entrada
    try:
        return entrada.previo(plan)
    except Exception:
        log.exception("No se pudo leer cómo estaba la obra")
        return None


def para_dueno(plan, telefono: str, motivo: str, lectura, cambio=None, antes=None, original="", pregunta=None, agotado=False) -> str | None:
    from . import entrada
    try:
        return entrada.para_dueno(plan, telefono, motivo, lectura, cambio, antes, original, pregunta, agotado)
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
        if "¿De qué departamento es" in respuesta:
            from . import imprevistos
            imprevistos.recordar(telefono, "foto", None, {"mensaje": msg_id, "archivo": archivo})
    except Exception:
        log.exception("No se pudo guardar la evidencia %s", msg_id)
        return "Recibí la foto, pero no pude guardarla. Mándamela de nuevo, por favor."
    try:
        from .. import terreno, whatsapp
        from . import entrada
        aviso = await asyncio.to_thread(entrada.aviso_foto, msg_id, telefono)
        if aviso and terreno.permitido(aviso[0].responsable):
            await enviar_al_dueno(*aviso)
    except Exception:
        log.exception("No se pudo avisar que llegó la foto %s", msg_id)
    return respuesta
