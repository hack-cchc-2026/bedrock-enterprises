"""La página de cada aviso al dueño. En WhatsApp va lo esencial y el enlace; aquí, los números y las soluciones."""
import json
import re
import secrets

from fastapi import HTTPException

from .. import config, db, obras
from . import base, datos, imprevistos
from . import modelos as m

SE_LEE, SE_ACTUA = 7 * 24 * 3600, 24 * 3600  # segundos


def guardar(plan: obras.Plan, x: dict, original: str, deshacer: int | None, propuesta: int | None) -> str:
    """Guarda el aviso como estaba al mandarlo y devuelve su enlace."""
    llave = secrets.token_urlsafe(16)
    with db.conexion() as con:
        con.execute("INSERT INTO avisos_detalle VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (llave, plan.responsable, plan.codigo, json.dumps(x, ensure_ascii=False), original, deshacer, propuesta, base.utc()))
    return f"{(config.PANEL_URL or 'http://localhost:8000').rstrip('/')}/panel/aviso/{llave}"


def _buscar(llave: str, dura: int) -> dict:
    f = None
    if re.fullmatch(r"[A-Za-z0-9_-]{22}", llave):
        with db.conexion() as con:
            f = con.execute("SELECT * FROM avisos_detalle WHERE llave=?", (llave,)).fetchone()
            # Si la obra cambió de dueño, el enlace antiguo deja de servir
            if f and not con.execute("SELECT 1 FROM equipo WHERE obra=? AND telefono=? AND rol='responsable'",
                                     (f["obra"], f["telefono"])).fetchone():
                f = None
    if not f or (base.ahora() - base.local(f["creado_en"])).total_seconds() > dura:
        raise HTTPException(404, "Este aviso ya no está disponible. Escribe «obras» en el WhatsApp de Catena para ver cómo van.")
    return dict(f)


def leer(llave: str) -> m.AvisoDetalle:
    f = _buscar(llave, SE_LEE)
    x, vigente = json.loads(f["datos"]), (base.ahora() - base.local(f["creado_en"])).total_seconds() < SE_ACTUA
    with db.conexion() as con:
        hay = lambda tabla, id_: bool(id_ and con.execute(f"SELECT 1 FROM {tabla} WHERE id=?", (id_,)).fetchone())  # noqa: E731
        deshacer, propuesta = hay("deshacer", f["deshacer"]), hay("propuestas", f["propuesta"])
        aplicado = bool(con.execute("SELECT 1 FROM imprevistos WHERE grupo=?", (f"mover-{f['propuesta']}",)).fetchone())
        plan = obras.Plan.model_validate_json(con.execute("SELECT plan FROM obras WHERE obra=?", (f["obra"],)).fetchone()[0])
    anulado = bool(f["deshacer"]) and not deshacer
    return m.AvisoDetalle(
        obra=datos.corto(plan.nombre), codigo=f["obra"], original=f["original"], creado_en=f["creado_en"],
        **{k: x[k] for k in ("nivel", "titulo", "quien", "que", "significa", "numeros", "conviene", "hacer")},
        anulado=anulado, aplicado=aplicado, se_anula=vigente and deshacer, se_aplica=vigente and propuesta and not anulado)


def aplicar(llave: str) -> m.Hecho:
    from . import recomendar
    f = _buscar(llave, SE_ACTUA)
    if not f["propuesta"]:
        raise HTTPException(404, "Este aviso no tiene un cambio para hacer.")
    recomendar.aplicar(f["telefono"], f["propuesta"])
    return m.Hecho(mensaje="Cambio hecho. Las dos obras ya lo tienen en cuenta.")


def anular(llave: str) -> m.Hecho:
    f = _buscar(llave, SE_ACTUA)
    r = imprevistos.anular(f["telefono"], f["deshacer"]) if f["deshacer"] else None
    if not r or r.startswith("Después"):
        raise HTTPException(409, r or "Este aviso ya no se puede anular.")
    return m.Hecho(mensaje="Aviso anulado. La obra volvió a como estaba.")
