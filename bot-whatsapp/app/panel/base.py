"""Tablas del panel y fechas en hora de Chile. No toca el esquema de db.py."""
import hashlib
import hmac
import secrets
from datetime import date, datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from .. import db

TZ = ZoneInfo("America/Santiago")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ficha_obra (
    obra TEXT PRIMARY KEY REFERENCES obras, descripcion TEXT NOT NULL, constructora TEXT NOT NULL,
    inicio TEXT NOT NULL, termino TEXT NOT NULL, fecha_corte TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS contratos (
    obra TEXT NOT NULL REFERENCES obras, numero INTEGER NOT NULL, fecha TEXT NOT NULL,
    motivo TEXT NOT NULL, condiciones TEXT NOT NULL, PRIMARY KEY (obra, numero)
);
CREATE TABLE IF NOT EXISTS rendimientos (   -- m² por día hábil que el dueño espera de cada uno
    obra TEXT NOT NULL REFERENCES obras, telefono TEXT NOT NULL, m2_dia REAL,
    costo INTEGER, pago TEXT NOT NULL DEFAULT 'dia', PRIMARY KEY (obra, telefono)   -- costo por día o por m²
);
CREATE TABLE IF NOT EXISTS parametros_obra (
    obra TEXT PRIMARY KEY REFERENCES obras, sabado INTEGER NOT NULL, feriados INTEGER NOT NULL,
    gasto_dia INTEGER, material_m2 INTEGER
);
CREATE TABLE IF NOT EXISTS imprevistos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, obra TEXT NOT NULL REFERENCES obras, tipo TEXT NOT NULL,
    persona TEXT, nombre TEXT NOT NULL, lotes TEXT NOT NULL, desde TEXT NOT NULL, hasta TEXT,
    m2 REAL, costo INTEGER, motivo TEXT NOT NULL, creado_en TEXT NOT NULL,
    mensaje TEXT, quien TEXT,            -- si llegó por WhatsApp
    pago TEXT NOT NULL DEFAULT 'dia', grupo TEXT   -- grupo: las dos mitades de mover a alguien de obra
);
CREATE TABLE IF NOT EXISTS avisos_detalle (   -- la página de cada aviso; la llave va en el enlace
    llave TEXT PRIMARY KEY, telefono TEXT NOT NULL, obra TEXT NOT NULL, datos TEXT NOT NULL, original TEXT NOT NULL,
    deshacer INTEGER, propuesta INTEGER, creado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS procesos (         -- lo que Catena hizo con cada mensaje, para mostrarlo en vivo
    id TEXT PRIMARY KEY, obra TEXT NOT NULL, datos TEXT NOT NULL, creado_en TEXT NOT NULL, actualizado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS propuestas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, telefono TEXT NOT NULL, datos TEXT NOT NULL, creado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_obra (telefono TEXT PRIMARY KEY, obra TEXT);   -- la obra que el dueño está viendo
CREATE TABLE IF NOT EXISTS mensaje_obra (mensaje TEXT PRIMARY KEY, obra TEXT NOT NULL);   -- avisos que puede citar
CREATE TABLE IF NOT EXISTS deshacer (
    id INTEGER PRIMARY KEY AUTOINCREMENT, telefono TEXT NOT NULL, obra TEXT NOT NULL, datos TEXT NOT NULL, creado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_pendiente (   -- lo último que Catena preguntó
    telefono TEXT PRIMARY KEY, tipo TEXT NOT NULL, obra TEXT, datos TEXT NOT NULL, creado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS personas (telefono TEXT PRIMARY KEY, nombre TEXT NOT NULL, oficio TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS frentes (
    obra TEXT REFERENCES obras, lote TEXT, bloqueado INTEGER NOT NULL, motivo TEXT, desde TEXT,
    PRIMARY KEY (obra, lote)
);
CREATE TABLE IF NOT EXISTS conversaciones (
    id TEXT PRIMARY KEY, telefono TEXT NOT NULL, direccion TEXT NOT NULL, tipo TEXT NOT NULL,
    texto TEXT NOT NULL, archivo TEXT, creado_en TEXT NOT NULL,
    obra TEXT, lote TEXT                 -- solo en los pedidos de foto
);
CREATE INDEX IF NOT EXISTS conversaciones_telefono ON conversaciones(telefono, creado_en);
CREATE TABLE IF NOT EXISTS evidencias (
    id INTEGER PRIMARY KEY AUTOINCREMENT, mensaje TEXT, obra TEXT NOT NULL REFERENCES obras,
    lote TEXT NOT NULL, archivo TEXT NOT NULL, nota TEXT NOT NULL DEFAULT '', creado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS problemas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, obra TEXT NOT NULL REFERENCES obras, mensaje TEXT UNIQUE,
    texto TEXT NOT NULL, resuelto_en TEXT, resuelto_por TEXT
);
CREATE TABLE IF NOT EXISTS cobros (
    id INTEGER PRIMARY KEY AUTOINCREMENT, obra TEXT NOT NULL REFERENCES obras, corte TEXT NOT NULL,
    estado TEXT NOT NULL, detalle TEXT NOT NULL, bruto INTEGER NOT NULL, devolucion INTEGER NOT NULL,
    retencion INTEGER NOT NULL, neto INTEGER NOT NULL, UNIQUE (obra, corte)
);
CREATE TABLE IF NOT EXISTS cobro_historial (
    cobro INTEGER NOT NULL REFERENCES cobros, estado TEXT NOT NULL, nota TEXT NOT NULL DEFAULT '',
    quien TEXT NOT NULL, creado_en TEXT NOT NULL, lote TEXT
);
CREATE TABLE IF NOT EXISTS gasto_obra (
    boleta INTEGER PRIMARY KEY REFERENCES boletas, obra TEXT NOT NULL REFERENCES obras
);
CREATE TABLE IF NOT EXISTS avisos_enviados (clave TEXT PRIMARY KEY, creado_en TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS panel_ajustes (clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS push_suscripciones (
    endpoint TEXT PRIMARY KEY, telefono TEXT NOT NULL, p256dh TEXT NOT NULL, auth TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS evidencias_mensaje ON evidencias(mensaje);

-- Toda incidencia que un maestro informe queda como problema abierto, venga por donde venga.
CREATE TRIGGER IF NOT EXISTS reporte_con_problema AFTER UPDATE OF lectura ON reportes
WHEN NEW.obra IS NOT NULL AND json_extract(NEW.lectura, '$.estado') != 'otro'
     AND trim(coalesce(json_extract(NEW.lectura, '$.incidencia'), '')) != ''
BEGIN
    INSERT OR IGNORE INTO problemas (obra, mensaje, texto)
    VALUES (NEW.obra, NEW.mensaje, trim(json_extract(NEW.lectura, '$.incidencia')));
END;
"""


def iniciar():
    with db.conexion() as con:
        con.executescript(ESQUEMA)
        if "mensaje" not in {f["name"] for f in con.execute("PRAGMA table_info(imprevistos)")}:
            con.execute("ALTER TABLE imprevistos ADD COLUMN mensaje TEXT")
            con.execute("ALTER TABLE imprevistos ADD COLUMN quien TEXT")
        if "grupo" not in {f["name"] for f in con.execute("PRAGMA table_info(imprevistos)")}:
            con.execute("ALTER TABLE imprevistos ADD COLUMN pago TEXT NOT NULL DEFAULT 'dia'")
            con.execute("ALTER TABLE imprevistos ADD COLUMN grupo TEXT")
        if "costo" not in {f["name"] for f in con.execute("PRAGMA table_info(rendimientos)")}:  # bases anteriores
            con.execute("ALTER TABLE rendimientos ADD COLUMN costo INTEGER")
            con.execute("ALTER TABLE rendimientos ADD COLUMN pago TEXT NOT NULL DEFAULT 'dia'")


def ajuste(clave: str, crear=None) -> str | None:
    with db.conexion() as con:
        if crear is not None:
            con.execute("INSERT OR IGNORE INTO panel_ajustes VALUES (?, ?)", (clave, crear))
        fila = con.execute("SELECT valor FROM panel_ajustes WHERE clave=?", (clave,)).fetchone()
    return fila[0] if fila else None


def secreto() -> bytes:
    return ajuste("secreto", secrets.token_hex(32)).encode()


def ficha_de(telefono: str) -> str:
    """Identifica a una persona en el panel sin mostrar su teléfono."""
    return hmac.new(secreto(), telefono.encode(), hashlib.sha256).hexdigest()[:12]


# --- Fechas ---------------------------------------------------------------
def ahora() -> datetime:
    return datetime.now(TZ)


def hoy() -> date:
    return ahora().date()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def local(iso: str) -> datetime:
    """Las boletas guardan la hora local sin zona; lo demás va en UTC."""
    d = datetime.fromisoformat(iso)
    return d.astimezone(TZ) if d.tzinfo else d.replace(tzinfo=TZ)


MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def cuando(d: date) -> str:
    """Como se habla: hoy, mañana, en 6 días, el 3 de enero."""
    dias = (d - hoy()).days
    if dias in (-1, 0, 1):
        return {-1: "ayer", 0: "hoy", 1: "mañana"}[dias]
    if 1 < dias <= 7:
        return f"en {dias} días"
    return f"el {d.day} de {MESES[d.month - 1]}"


def pesos(n: int) -> str:
    return "$" + f"{n:,}".replace(",", ".")


def numero(n: float) -> str:
    return f"{n:.2f}".rstrip("0").rstrip(".").replace(".", ",")


# --- Conversaciones -------------------------------------------------------
def anotar_entrada(con, msg: dict):
    tipo = msg.get("type", "otro")
    cuerpo = msg.get(tipo) if isinstance(msg.get(tipo), dict) else {}
    con.execute(
        "INSERT OR IGNORE INTO conversaciones VALUES (?, ?, 'entrada', ?, ?, NULL, ?, NULL, NULL)",
        (msg["id"], msg["from"], tipo, cuerpo.get("body") or cuerpo.get("caption")
         or (cuerpo.get("button_reply") or cuerpo.get("list_reply") or {}).get("title") or "", utc()),
    )


def anotar_salida(telefono: str, texto: str, tipo="text", obra=None, lote=None):
    with db.conexion() as con:
        con.execute(
            "INSERT INTO conversaciones VALUES (?, ?, 'salida', ?, ?, NULL, ?, ?, ?)",
            (f"sal-{uuid4().hex}", telefono, tipo, texto, utc(), obra, lote),
        )


def escribio_hace_poco(telefono: str) -> bool:
    """WhatsApp solo permite texto libre dentro de las 24 horas desde su último mensaje."""
    with db.conexion() as con:
        fila = con.execute(
            """SELECT max(creado_en) FROM conversaciones
               WHERE telefono=? AND direccion='entrada' AND tipo!='panel'""", (telefono,)).fetchone()
    return bool(fila[0]) and (ahora() - local(fila[0])).total_seconds() < 24 * 3600
