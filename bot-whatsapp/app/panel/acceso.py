"""Entrada sin contraseña: enlace firmado con HMAC que deja una cookie."""
import hashlib
import hmac
import time

from fastapi import Cookie, HTTPException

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


def dueno(panel: str | None = Cookie(None, include_in_schema=False)) -> str:
    tel = leer(panel, "sesion")
    if not tel or not obras.asignaciones(tel, "responsable"):
        raise HTTPException(401, "Escribe «panel» por WhatsApp para entrar")
    return tel


def enlace(tel: str, origen: str | None = None, obra: str | None = None) -> str:
    origen = origen or config.PANEL_URL or "http://localhost:8000"
    return f"{origen.rstrip('/')}/panel/entrar?t={firmar(tel, 'enlace')}" + (f"&obra={obra}" if obra else "")
