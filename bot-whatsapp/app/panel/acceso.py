"""Entrada sin contraseña: enlace firmado con HMAC que deja una cookie."""
import hashlib
import hmac
import json
import os
import re
import time

from fastapi import Cookie, HTTPException, Request

from .. import config, obras
from . import base

DURA = {"enlace": 30 * 60, "sesion": 7 * 24 * 3600}


def _firma(tel: str, vence: str, uso: str) -> str:
    # `uso` evita que un enlace copiado sirva como cookie
    return hmac.new(base.secreto(), f"{uso}.{tel}.{vence}".encode(), hashlib.sha256).hexdigest()


def firmar(tel: str, uso: str) -> str:
    vence = str(int(time.time()) + DURA[uso])
    return f"{tel}.{vence}.{_firma(tel, vence, uso)}"


def leer(ficha: str | None, uso: str) -> str | None:
    partes = (ficha or "").split(".")
    if len(partes) != 3 or not ficha.isascii() or not partes[0].isdigit() or not partes[1].isdigit():
        return None
    tel, vence, firma = partes
    if not hmac.compare_digest(firma, _firma(tel, vence, uso)) or int(vence) < time.time():
        return None
    return tel


# El chat del dueño trae enlaces que dan su acceso: quien solo mira no lo puede leer
PRIVADO = re.compile(r"/panel/api/(demo/|archivo/c|push/)")


def jefe_de_la_demo() -> str | None:
    """Con MODO_DEMO, /panel se puede mirar sin entrar. Se cierra con PANEL_ABIERTO=0. Fuera de la demo, nunca."""
    if os.getenv("MODO_DEMO") != "1" or os.getenv("PANEL_ABIERTO", "1") == "0":
        return None
    tel = (json.loads(base.ajuste("demo") or "null") or {}).get("jefe") or "00000000001"
    return tel if obras.asignaciones(tel, "responsable") else None


def dueno(request: Request, panel: str | None = Cookie(None, include_in_schema=False)) -> str:
    tel = leer(panel, "sesion")
    if tel and obras.asignaciones(tel, "responsable"):
        return tel
    if not (visto := jefe_de_la_demo()):
        raise HTTPException(401, "Escribe «panel» por WhatsApp para entrar")
    ruta = request.url.path
    # Simular no guarda nada
    if PRIVADO.match(ruta) or not (request.method == "GET" or ruta.endswith("/simular")):
        raise HTTPException(403, "Estás mirando el panel. Solo el jefe puede hacer cambios.")
    request.state.visita = True
    return visto


def enlace(tel: str, origen: str | None = None, obra: str | None = None) -> str:
    origen = origen or config.PANEL_URL or "http://localhost:8000"
    return f"{origen.rstrip('/')}/panel/entrar?t={firmar(tel, 'enlace')}" + (f"&obra={obra}" if obra else "")
