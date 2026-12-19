"""Agrega al panel una obra ya importada con app.bitacora. Uso, desde bot-whatsapp:

    python -m app.panel.ficha CODIGO --inicio 2026-12-01 --termino 2027-01-15 --corte 2026-12-30 \\
        --constructora "Nombre" --descripcion "Cerámica de baños"
"""
import argparse
from datetime import date

from .. import db
from . import base


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("codigo")
    for campo in ("inicio", "termino", "corte"):
        p.add_argument(f"--{campo}", type=date.fromisoformat, required=True)
    p.add_argument("--constructora", required=True)
    p.add_argument("--descripcion", required=True)
    a = p.parse_args()
    if a.termino <= a.inicio:
        p.error("El término debe ser posterior al inicio")
    db.iniciar()
    base.iniciar()
    with db.conexion() as con:
        if not con.execute("SELECT 1 FROM obras WHERE obra=?", (a.codigo,)).fetchone():
            p.error("Obra desconocida. Impórtala primero con app.bitacora")
        con.execute("INSERT OR REPLACE INTO ficha_obra VALUES (?, ?, ?, ?, ?, ?)", (
            a.codigo, a.descripcion, a.constructora, a.inicio.isoformat(), a.termino.isoformat(), a.corte.isoformat()))
    print(f"{a.codigo} ya aparece en el panel")


if __name__ == "__main__":
    main()
