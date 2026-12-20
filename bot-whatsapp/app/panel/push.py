"""Web Push del panel. No incluir texto de WhatsApp ni montos en la pantalla bloqueada."""
import base64
import json
import logging
import os
from urllib.parse import quote

import requests
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import BaseModel, Field, field_validator
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

from .. import config, db
from . import base

log = logging.getLogger("panel.push")


class Destino(BaseModel):
    endpoint: str = Field(max_length=2048, pattern=(
        r"^https://(fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|"
        r"([a-z0-9-]+\.)*push\.apple\.com|([a-z0-9-]+\.)*notify\.windows\.com)/[!-~]+$"
    ))


class Claves(BaseModel):
    auth: str = Field(pattern=r"^[A-Za-z0-9_-]{22}$")
    p256dh: str = Field(pattern=r"^[A-Za-z0-9_-]{87}$")

    @field_validator("p256dh")
    @classmethod
    def validar_clave(cls, valor):
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), base64.urlsafe_b64decode(valor + "="))
        return valor


class Suscripcion(Destino):
    keys: Claves


def vapid():
    pem = base.ajuste("push_vapid")
    if not pem:
        nueva = Vapid()
        nueva.generate_keys()
        pem = base.ajuste("push_vapid", nueva.private_pem().decode())
    return Vapid.from_pem(pem.encode())


def publica():
    raw = vapid().public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def activo(tel, endpoint):
    with db.conexion() as con:
        return bool(con.execute("SELECT 1 FROM push_suscripciones WHERE telefono=? AND endpoint=?",
                                (tel, endpoint)).fetchone())


def guardar(tel, suscripcion):
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO push_suscripciones VALUES (?, ?, ?, ?)",
                    (suscripcion.endpoint, tel, suscripcion.keys.p256dh, suscripcion.keys.auth))


def borrar(tel, endpoint):
    with db.conexion() as con:
        con.execute("DELETE FROM push_suscripciones WHERE telefono=? AND endpoint=?", (tel, endpoint))


# La prioridad permite agrupar foto, avance e incidencia del mismo mensaje.
CAMBIOS = """
WITH cambios(obra, prioridad) AS (
    SELECT obra, 1 FROM problemas WHERE mensaje=:id
    UNION ALL SELECT obra, 1 FROM imprevistos WHERE mensaje=:id
    UNION ALL SELECT obra, 2 FROM reportes WHERE mensaje=:id AND incremento != 0
    UNION ALL SELECT obra, 3 FROM evidencias WHERE mensaje=:id
    UNION ALL SELECT e.obra, 4 FROM boletas b JOIN equipo e ON e.telefono=b.telefono
        LEFT JOIN gasto_obra g ON g.boleta=b.id
        WHERE b.wa_message_id=:id AND b.es_documento_valido=1 AND b.anulada=0
          AND (g.obra IS NULL OR e.obra=g.obra)
)
SELECT s.*, c.obra, min(c.prioridad) AS prioridad
FROM cambios c JOIN equipo e ON c.obra=e.obra AND e.rol='responsable'
JOIN push_suscripciones s ON s.telefono=e.telefono
GROUP BY s.endpoint
"""
TITULOS = {1: "Nueva incidencia", 2: "Avance actualizado", 3: "Foto por revisar", 4: "Nuevo gasto"}


class SinRedireccion(requests.Session):
    def post(self, url, **kwargs):
        return super().post(url, allow_redirects=False, **kwargs)


def notificar(mensaje):
    with db.conexion() as con:
        destinos = con.execute(CAMBIOS, {"id": mensaje}).fetchall()
    if not destinos:
        return
    clave = vapid()
    origen = config.PANEL_URL if config.PANEL_URL.startswith("https://") else ""
    contacto = os.getenv("VAPID_SUBJECT") or origen or "mailto:admin@localhost"
    for fila in destinos:
        prioridad = fila["prioridad"]
        ruta = "gastos" if prioridad == 4 else "obras/" + quote(fila["obra"], safe="")
        try:
            with SinRedireccion() as sesion:
                webpush(
                    subscription_info={"endpoint": fila["endpoint"],
                                       "keys": {"p256dh": fila["p256dh"], "auth": fila["auth"]}},
                    data=json.dumps({"titulo": TITULOS[prioridad], "ruta": "/panel/" + ruta}),
                    vapid_private_key=clave, vapid_claims={"sub": contacto},
                    ttl=3600, timeout=5, requests_session=sesion,
                )
        except WebPushException as exc:
            if exc.status_code in (404, 410):
                borrar(fila["telefono"], fila["endpoint"])
            else:
                log.warning("Falló Web Push (estado %s)", exc.status_code)
        except Exception as exc:
            log.warning("Falló Web Push (%s)", type(exc).__name__)
