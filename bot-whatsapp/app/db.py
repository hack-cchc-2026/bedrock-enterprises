"""Base de datos SQLite: guarda cada boleta procesada."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from . import config

ESQUEMA = """
CREATE TABLE IF NOT EXISTS obras (obra TEXT PRIMARY KEY, plan TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS equipo (
    obra TEXT REFERENCES obras, telefono TEXT, rol TEXT,
    PRIMARY KEY (telefono, rol, obra)
);
CREATE TABLE IF NOT EXISTS lotes (
    obra TEXT REFERENCES obras, lote TEXT, area INTEGER NOT NULL CHECK(area > 0),
    porcentaje INTEGER NOT NULL CHECK(porcentaje BETWEEN 0 AND 100),
    anterior INTEGER NOT NULL, respaldo TEXT, revisado_en TEXT,
    PRIMARY KEY (obra, lote)
);
CREATE TABLE IF NOT EXISTS reportes (
    mensaje TEXT PRIMARY KEY, telefono TEXT NOT NULL, recibido TEXT NOT NULL,
    original TEXT NOT NULL, obra TEXT REFERENCES obras, motivo TEXT NOT NULL, lectura TEXT, incremento INTEGER
);
CREATE INDEX IF NOT EXISTS reportes_obra ON reportes(obra);

CREATE TABLE IF NOT EXISTS boletas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    wa_message_id   TEXT UNIQUE,          -- evita procesar dos veces el mismo mensaje
    telefono        TEXT NOT NULL,
    nombre_contacto TEXT,
    recibido_en     TEXT NOT NULL,
    archivo         TEXT,
    es_documento_valido INTEGER,
    tipo_documento  TEXT,
    rut_emisor      TEXT,
    razon_social    TEXT,
    folio           TEXT,
    fecha_emision   TEXT,
    monto_neto      INTEGER,
    iva             INTEGER,
    monto_total     INTEGER,
    medio_pago      TEXT,
    categoria       TEXT,
    items_json      TEXT,
    legible         INTEGER,
    observaciones   TEXT,
    anulada         INTEGER DEFAULT 0,
    transcripcion   TEXT                  -- lo que dijo el trabajador, si mandó un audio
);
CREATE TABLE IF NOT EXISTS mensajes_vistos (
    wa_message_id TEXT PRIMARY KEY,
    visto_en      TEXT NOT NULL
);
"""


@contextmanager
def conexion():
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()


def iniciar():
    with conexion() as con:
        con.executescript(ESQUEMA)
        # Migración: bases creadas antes de aceptar audios no tienen esta columna
        columnas = {fila["name"] for fila in con.execute("PRAGMA table_info(boletas)")}
        if "transcripcion" not in columnas:
            con.execute("ALTER TABLE boletas ADD COLUMN transcripcion TEXT")


def marcar_visto(con, wa_message_id: str) -> bool:
    """Comparte transacción con el registro de terreno previo al HTTP 200."""
    return con.execute(
        "INSERT INTO mensajes_vistos VALUES (?, ?) ON CONFLICT DO NOTHING",
        (wa_message_id, datetime.now().isoformat(timespec="seconds")),
    ).rowcount == 1


def guardar_boleta(wa_message_id, telefono, nombre, archivo, datos: dict) -> int:
    with conexion() as con:
        cur = con.execute(
            """INSERT INTO boletas (wa_message_id, telefono, nombre_contacto, recibido_en, archivo,
                es_documento_valido, tipo_documento, rut_emisor, razon_social, folio, fecha_emision,
                monto_neto, iva, monto_total, medio_pago, categoria, items_json, legible, observaciones,
                transcripcion)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                wa_message_id, telefono, nombre, datetime.now().isoformat(timespec="seconds"), archivo,
                int(bool(datos.get("es_documento_valido"))), datos.get("tipo_documento"),
                datos.get("rut_emisor"), datos.get("razon_social"), datos.get("folio"),
                datos.get("fecha_emision"), datos.get("monto_neto"), datos.get("iva"),
                datos.get("monto_total"), datos.get("medio_pago"), datos.get("categoria"),
                json.dumps(datos.get("items") or [], ensure_ascii=False),
                int(bool(datos.get("legible"))), datos.get("observaciones"),
                datos.get("transcripcion"),
            ),
        )
        return cur.lastrowid


def resumen_mes(telefono: str, anio_mes: str | None = None) -> dict:
    """Total y cantidad de boletas del mes (según la fecha en que se recibieron)."""
    anio_mes = anio_mes or datetime.now().strftime("%Y-%m")
    with conexion() as con:
        filas = con.execute(
            """SELECT categoria, COUNT(*) n, COALESCE(SUM(monto_total),0) total
               FROM boletas
               WHERE telefono=? AND anulada=0 AND es_documento_valido=1
                 AND substr(recibido_en,1,7)=?
               GROUP BY categoria ORDER BY total DESC""",
            (telefono, anio_mes),
        ).fetchall()
    return {
        "anio_mes": anio_mes,
        "por_categoria": [dict(f) for f in filas],
        "cantidad": sum(f["n"] for f in filas),
        "total": sum(f["total"] for f in filas),
    }


def anular_ultima(telefono: str) -> dict | None:
    with conexion() as con:
        fila = con.execute(
            "SELECT * FROM boletas WHERE telefono=? AND anulada=0 ORDER BY id DESC LIMIT 1",
            (telefono,),
        ).fetchone()
        if fila is None:
            return None
        con.execute("UPDATE boletas SET anulada=1 WHERE id=?", (fila["id"],))
        return dict(fila)


def todas() -> list[dict]:
    with conexion() as con:
        return [dict(f) for f in con.execute("SELECT * FROM boletas ORDER BY id").fetchall()]
