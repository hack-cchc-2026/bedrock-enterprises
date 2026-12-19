"""Administración local de obras. Ejecutar desde bot-whatsapp con python -m app.bitacora."""
import argparse
import asyncio
import json
from pathlib import Path

from . import db, obras


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="accion", required=True)
    commands.add_parser("importar").add_argument("archivo", type=Path)
    commands.add_parser("resumen").add_argument("codigo")
    commands.add_parser("pendientes")
    resolver = commands.add_parser("procesar")
    resolver.add_argument("mensaje")
    resolver.add_argument("codigo")
    args = parser.parse_args()
    db.iniciar()
    if args.accion == "importar":
        plan = obras.Plan.model_validate_json(args.archivo.read_bytes())
        obras.importar(plan)
        print(f"{plan.codigo} · {len(plan.superficies)} departamentos")
        return
    if args.accion == "procesar":
        from . import terreno
        if not asyncio.run(terreno.procesar(args.mensaje, args.codigo, notificar=False)):
            parser.error("Reporte inexistente, procesado o fuera de alcance")
        print("Intento registrado. Revise el resumen y los pendientes.")
        return
    with db.conexion() as con:
        if args.accion == "pendientes":
            datos = [dict(f) for f in con.execute("SELECT * FROM reportes WHERE lectura IS NULL")]
        else:
            fila = con.execute("SELECT plan FROM obras WHERE obra=?", (args.codigo,)).fetchone()
            if not fila:
                parser.error("Obra desconocida")
            datos = obras.resumen(obras.Plan.model_validate_json(fila["plan"]))
    print(json.dumps(datos, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
