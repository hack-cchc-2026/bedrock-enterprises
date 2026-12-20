"""Lo que el dueño puede cambiar. Nada de esto cobra ni le escribe a la constructora."""
import json
import logging
import os
import re
from difflib import SequenceMatcher
from uuid import uuid4

from fastapi import HTTPException

from .. import config, db, obras, whatsapp
from . import base, consultas, datos, es_demo, imprevistos, proceso
from . import modelos as m

log = logging.getLogger("panel")


def _lote(v, lote: str):
    x = v.lotes.get(lote)
    if not x:
        raise HTTPException(404, "No encontramos ese departamento")
    return x


def _editable(x):
    if x.estado == "reconocido":
        raise HTTPException(409, f"El {x.lote} ya entró en un cobro anterior. No se puede cambiar.")
    if x.congelado:
        raise HTTPException(409, f"El {x.lote} ya está en un cobro aprobado. No se puede cambiar.")


def respaldo(tel: str, codigo: str, lote: str, d: m.RespaldoEntrada) -> m.Hecho:
    v = datos.mi_obra(tel, codigo)
    x = _lote(v, lote)
    _editable(x)
    if d.quitar:
        with db.conexion() as con:
            con.execute("UPDATE lotes SET respaldo=NULL, revisado_en=NULL WHERE obra=? AND lote=? AND anterior=0",
                        (codigo, lote))
        return m.Hecho(mensaje=f"El {lote} quedó otra vez sin respaldo.")
    if d.tipo == "foto" and not hay_foto(codigo, lote):
        raise HTTPException(409, f"No ha llegado ninguna foto del {lote}. Pídela o súbela. Si lo revisaste de otra forma, anota cómo.")
    if d.tipo != "foto" and not re.search(r"\w", d.referencia):
        raise HTTPException(422, "Escribe el número del acta, el folio o quién lo revisó. Así se puede comprobar después.")
    referencia = d.tipo + (f": {d.referencia.strip()}" if d.referencia.strip() else "")
    antes = proceso.cifras_de(codigo)
    if not obras.validar(v.plan, lote, referencia):
        raise HTTPException(409, f"El {lote} todavía no está terminado o ya tiene respaldo.")
    proceso.suceso(codigo, datos.nombre(tel), f"{lote} listo para cobrar", f"Revisó el {lote} y lo aprobó", lotes=[lote], antes=antes, pasos=[
        ("reviso", "Comprobó el respaldo", "Foto guardada" if d.tipo == "foto" else f"{d.tipo.capitalize()}: {d.referencia.strip()}"),
        ("calculo", "Sumó el departamento al cobro", "Ya descuenta anticipo y retención.")])
    return m.Hecho(mensaje=f"El {lote} quedó listo para cobrar.")


def hay_foto(codigo: str, lote: str) -> bool:
    """La fila y también el archivo: una foto que no se puede abrir no respalda nada."""
    with db.conexion() as con:
        filas = con.execute("SELECT archivo FROM evidencias WHERE obra=? AND lote=?", (codigo, lote)).fetchall()
    return any(os.path.isfile(f["archivo"]) for f in filas)


def rendimiento(tel: str, codigo: str, persona: str, d: m.RendimientoEntrada) -> m.Hecho:
    datos.mi_obra(tel, codigo)
    with db.conexion() as con:
        equipo = [f[0] for f in con.execute("SELECT telefono FROM equipo WHERE obra=? AND rol='maestro'", (codigo,))]
    quien = next((t for t in equipo if base.ficha_de(t) == persona), None)
    if not quien:
        raise HTTPException(404, "No encontramos a esa persona en la obra")
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO rendimientos VALUES (?, ?, ?, ?, ?)", (codigo, quien, d.m2_dia, d.costo, d.pago))
    return m.Hecho(mensaje=f"Guardamos los datos de {datos.nombre(quien)}. La estimación ya los usa.")


def corregir(tel: str, codigo: str, lote: str, porcentaje: int) -> m.Hecho:
    v = datos.mi_obra(tel, codigo)
    x = _lote(v, lote)
    _editable(x)
    if x.respaldo:
        raise HTTPException(409, f"El {lote} tiene respaldo. Quítalo antes de corregir el avance.")
    lectura = obras.Lectura(estado="claro", incidencia="", avances=[
        obras.Avance(departamento=lote, porcentaje_acumulado=porcentaje)])
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        previo = con.execute("SELECT porcentaje FROM lotes WHERE obra=? AND lote=?", (codigo, lote)).fetchone()[0]
        if previo == porcentaje:
            return m.Hecho(mensaje=f"El {lote} ya estaba en {porcentaje}%.")
        con.execute("UPDATE lotes SET porcentaje=? WHERE obra=? AND lote=?", (porcentaje, codigo, lote))
        # Queda en la misma bitácora que los mensajes de los maestros
        con.execute(
            """INSERT INTO reportes (mensaje, telefono, recibido, original, obra, motivo, lectura, incremento)
               VALUES (?, ?, ?, ?, ?, '', ?, ?)""",
            (f"panel-{uuid4().hex}", tel, base.utc(),
             f"Corrección en el panel: el {lote} pasa de {previo}% a {porcentaje}%.", codigo,
             lectura.model_dump_json(),
             obras._instalado(x.area, porcentaje) - obras._instalado(x.area, previo)))
    return m.Hecho(mensaje=f"El {lote} quedó en {porcentaje}%.")


def bloquear(tel: str, codigo: str, lote: str, d: m.BloquearEntrada) -> m.Hecho:
    x = _lote(datos.mi_obra(tel, codigo), lote)
    if d.bloqueado and x.pct == 100:
        raise HTTPException(409, f"El {lote} ya está terminado.")
    with db.conexion() as con:
        con.execute("INSERT OR REPLACE INTO frentes VALUES (?, ?, ?, ?, ?)",
                    (codigo, lote, d.bloqueado, d.motivo.strip() or None, base.utc()))
        if not d.bloqueado:  # también se abre lo que un maestro avisó por WhatsApp
            c = imprevistos.Cambio(con, datos.mi_obra(tel, codigo), tel, None)
            for f in imprevistos.abiertos(codigo):
                if f["tipo"] == "cancha" and lote in f["lotes"]:
                    c.cerrar(f, [lote])
    return m.Hecho(mensaje=f"El {lote} quedó marcado: no se puede trabajar." if d.bloqueado
                   else f"El {lote} se puede trabajar de nuevo.")


async def pedir_foto(tel: str, codigo: str, lote: str) -> m.Hecho:
    v = datos.mi_obra(tel, codigo)
    x = _lote(v, lote)
    _editable(x)
    maestro = datos.maestro_de(v.plan, lote)
    pila = datos.nombre(maestro)
    pila = pila if pila.startswith("Teléfono") else pila.split()[0]
    if not es_demo(maestro) and not base.escribio_hace_poco(maestro):
        raise HTTPException(409, f"{pila} no ha escrito en las últimas 24 horas y WhatsApp no deja "
                                 "mandarle el mensaje. Llámalo por teléfono.")
    texto = (f"Hola. Falta la foto del {lote} en {v.corto}. Mándamela por aquí con el número "
             f"del departamento, por ejemplo: «{lote} terminado».")
    # El pedido queda anotado para saber a qué departamento pertenece la próxima foto
    base.anotar_salida(maestro, texto, "pedir-foto", codigo, lote)
    if not es_demo(maestro) and await whatsapp.enviar_texto(maestro, texto) is False:
        raise HTTPException(502, f"WhatsApp no le entregó el mensaje a {pila}. Falta agregar su número a los "
                                 "destinatarios autorizados en Meta.")
    return m.Hecho(mensaje=f"Le pedí la foto del {lote} a {pila} por WhatsApp.")


async def avisar_maestro(hecho: m.Hecho, maestro: str, texto: str) -> m.Hecho:
    """Le cuenta al maestro lo que decidió su jefe, sin montos. Si no le llega, la decisión igual vale."""
    pila = datos.nombre(maestro).split()[0]
    llega = es_demo(maestro) or base.escribio_hace_poco(maestro)
    try:
        llega = llega and await whatsapp.enviar_texto(maestro, texto) is not False
    except Exception as e:
        log.warning("No se pudo avisar al maestro (%s)", type(e).__name__)
        llega = False
    return m.Hecho(mensaje=hecho.mensaje + (f" Le avisé a {pila}." if llega else f" A {pila} no le llegó el aviso."))


def _extension(contenido: bytes) -> str | None:
    if contenido.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if contenido.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return "webp"
    return None


def _anotar_evidencia(codigo, lote, archivo, nota="", mensaje=None):
    with db.conexion() as con:
        con.execute("INSERT INTO evidencias (mensaje, obra, lote, archivo, nota, creado_en) VALUES (?,?,?,?,?,?)",
                    (mensaje, codigo, lote, archivo, nota, base.utc()))


def subir_foto(tel: str, codigo: str, lote: str, contenido: bytes) -> m.Hecho:
    _lote(datos.mi_obra(tel, codigo), lote)
    ext = _extension(contenido)
    if not ext:
        raise HTTPException(415, "Ese archivo no es una foto. Sube un JPG, PNG o WebP.")
    carpeta = os.path.join(config.ARCHIVOS_DIR, "evidencias")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, f"{uuid4().hex}.{ext}")
    with open(ruta, "wb") as f:
        f.write(contenido)
    _anotar_evidencia(codigo, lote, ruta, f"Subida por {datos.nombre(tel)}")
    return m.Hecho(mensaje=f"Foto guardada en el {lote}. Falta marcar que la revisaste.")


def obras_nombradas(planes, texto: str) -> list:
    t = consultas.limpio(texto)
    exactas = [p for p in planes if re.search(rf"\b{re.escape(p.codigo)}\b", t) or consultas.limpio(datos.corto(p.nombre)) in t]
    if exactas:
        return exactas
    # Whisper escribe los nombres propios como suenan: «Los Volvos» por «Los Boldos»
    palabras, parecidas = re.findall(r"\w+", t), []
    for p in planes:
        dicho = consultas.limpio(datos.corto(p.nombre))
        n = len(dicho.split())
        parecidas.append((max((SequenceMatcher(None, dicho, " ".join(palabras[i:i + n])).ratio()
                               for i in range(len(palabras) - n + 1)), default=0), p))
    mejor, plan = max(parecidas, key=lambda x: x[0], default=(0, None))
    return [plan] if mejor >= 0.8 else []


def fotos_pedidas(telefono: str) -> list[tuple[str, str]]:
    """(obra, departamento) de lo que se le pidió hoy a esta persona y todavía no manda."""
    with db.conexion() as con:
        pedidos = {(f["obra"], f["lote"]): f["cuando"] for f in con.execute(
            """SELECT c.obra, c.lote, max(c.creado_en) cuando FROM conversaciones c JOIN lotes l ON l.obra=c.obra AND l.lote=c.lote
               WHERE c.telefono=? AND c.tipo='pedir-foto' AND l.porcentaje=100 AND l.respaldo IS NULL
               GROUP BY c.obra, c.lote ORDER BY cuando, c.lote""", (telefono,))}
    def llego(obra, lote, cuando):
        return any(base.local(e.creado_en) >= base.local(cuando) for e in datos.evidencias(obra).get(lote, []))
    return [(o, x) for (o, x), cuando in pedidos.items()
            if (base.ahora() - base.local(cuando)).total_seconds() < 24 * 3600 and not llego(o, x, cuando)]


def guardar_evidencia(telefono: str, msg_id: str, archivo: str, texto: str, confirmado=False) -> str:
    """`confirmado`: respondió el número cuando se le preguntó de cuál era."""
    planes = obras.asignaciones(telefono, "maestro") or obras.asignaciones(telefono, "responsable")
    if not planes:
        return "Recibí la foto, pero tu número no está en ninguna obra. Avísale a tu jefe."
    bajo = (texto or "").lower()
    if len(planes) > 1:
        planes = obras_nombradas(planes, bajo) or planes
    candidatos = [(p, lote) for p in planes for lote in p.superficies if datos.menciona(bajo, lote)]
    pedidas = [lote for o, lote in fotos_pedidas(telefono) if any(p.codigo == o for p in planes)]
    if not candidatos and not re.search(r"(?<!\w)\d{3,4}(?!\w)", bajo):  # no nombró ninguno: ¿se le pidió una foto?
        if len(pedidas) > 1:
            return f"Me llegó la foto. ¿De qué departamento es, del {' o del '.join(pedidas)}? Respóndeme solo el número."
        candidatos = [(p, lote) for p in planes for lote in pedidas if lote in p.superficies]
    if not candidatos:
        return "Me llegó la foto. ¿De qué departamento es? Respóndeme solo el número, por ejemplo: «202»."
    if len({p.codigo for p, _ in candidatos}) > 1:
        return "Me llegó la foto. ¿De qué obra es? Mándamela de nuevo con la obra y el número del departamento."
    cobrados = [lote for p, lote in candidatos if lote in p.anteriores]
    if cobrados:
        return f"El {' y el '.join(cobrados)} ya se cobró en un corte anterior, así que no guardé la foto. ¿Era de otro departamento?"
    if pedidas and not confirmado and not re.search(r"termin|list[oa]|avan", bajo):
        with db.conexion() as con:
            sin = [lote for p, lote in candidatos if lote not in pedidas
                   and con.execute("SELECT 1 FROM lotes WHERE obra=? AND lote=? AND porcentaje<100", (p.codigo, lote)).fetchone()]
        if sin:  # se le pidió la del 204 y manda la de otro que ni siquiera está terminado
            return (f"Te pedí la foto del {' y del '.join(pedidas)}, pero esta dice {sin[0]}, que todavía no está terminado. "
                    "¿De qué departamento es? Respóndeme solo el número.")
    for plan, lote in candidatos:
        _anotar_evidencia(plan.codigo, lote, archivo, (texto or "").strip(), msg_id)
    lotes = " y ".join(lote for _, lote in candidatos)
    with db.conexion() as con:
        f = con.execute("SELECT id FROM evidencias WHERE mensaje=? ORDER BY id LIMIT 1", (msg_id,)).fetchone()
    proceso.suceso(candidatos[0][0].codigo, datos.nombre(telefono), "Llegó una foto", (texto or "").strip() or f"Foto del {lotes}", tono="buena",
                   lotes=[lote for _, lote in candidatos], via="foto", foto=f"/panel/api/archivo/e{f[0]}" if f else None, id_=f"f-{msg_id}", pasos=[
                       ("entendio", "Ubicó la foto", f"Departamento {lotes}"),
                       ("aviso", "Espera la revisión del jefe", "Una foto no suma plata hasta que alguien la aprueba.")])
    faltan = [x for x in pedidas if x not in {lote for _, lote in candidatos}]
    return (f"Listo, guardé la foto del {lotes} en {datos.corto(candidatos[0][0].nombre)}. Ahora la revisa tu jefe."
            + (f"\n\n📷 *Todavía me falta la del {' y la del '.join(faltan)}*" if faltan else ""))


def resolver(tel: str, id: int, resuelto: bool) -> m.Hecho:
    with db.conexion() as con:
        hecho = con.execute(
            """UPDATE problemas SET resuelto_en=?, resuelto_por=? WHERE id=? AND obra IN
               (SELECT obra FROM equipo WHERE telefono=? AND rol='responsable')""",
            (base.utc() if resuelto else None, tel if resuelto else None, id, tel)).rowcount
        # El imprevisto que nació del mismo mensaje deja de sumar días
        f = con.execute("""SELECT i.*, p.obra AS o FROM problemas p JOIN imprevistos i ON i.mensaje=p.mensaje AND i.obra=p.obra
                           WHERE p.id=? AND (i.hasta IS NULL OR i.hasta>=?) AND i.tipo!='rehacer'""",
                        (id, base.hoy().isoformat())).fetchone() if hecho and resuelto else None
        if f:
            fila = {k: f[k] for k in f.keys() if k != "o"} | {"lotes": json.loads(f["lotes"])}
            imprevistos.Cambio(con, datos.mi_obra(tel, f["o"]), tel, None).cerrar(fila)
    if not hecho:
        raise HTTPException(404, "No encontramos ese problema")
    return m.Hecho(mensaje="Problema resuelto." if resuelto else "El problema quedó abierto de nuevo.")


def _mi_boleta(tel, id):
    b = next((b for b in datos.boletas(tel, anuladas=True) if b["id"] == id), None)
    if not b:
        raise HTTPException(404, "No encontramos esa boleta")
    return b


def gasto_obra(tel: str, id: int, codigo: str | None) -> m.Hecho:
    _mi_boleta(tel, id)
    mias = {p.codigo: p.nombre for p in obras.asignaciones(tel, "responsable")}
    if codigo is not None and codigo not in mias:
        raise HTTPException(404, "No encontramos esa obra")
    with db.conexion() as con:
        con.execute("DELETE FROM gasto_obra WHERE boleta=?", (id,))
        if codigo:
            con.execute("INSERT INTO gasto_obra VALUES (?, ?)", (id, codigo))
    return m.Hecho(mensaje=f"La boleta quedó en {mias[codigo]}." if codigo else "La boleta quedó sin obra.")


def anular_gasto(tel: str, id: int, anular: bool) -> m.Hecho:
    _mi_boleta(tel, id)
    with db.conexion() as con:
        con.execute("UPDATE boletas SET anulada=? WHERE id=?", (anular, id))
    return m.Hecho(mensaje="La boleta quedó descartada." if anular else "La boleta volvió a la lista.")


# --- Cobros ---------------------------------------------------------------
def _paso(con, cobro, estado, nota, tel, lote=None):
    con.execute("INSERT INTO cobro_historial VALUES (?, ?, ?, ?, ?, ?)",
                (cobro, estado, nota, datos.nombre(tel), base.utc(), lote))


def aprobar(tel: str, codigo: str, neto: int) -> m.Hecho:
    v = datos.mi_obra(tel, codigo)
    if v.cobro and v.cobro["estado"] not in ("preparado", "observado"):
        raise HTTPException(409, "Este cobro ya se presentó.")
    c = datos.armar_cobro(v)
    if not c.neto:
        raise HTTPException(409, "Todavía no hay nada listo para cobrar.")
    if c.neto != neto:
        raise HTTPException(409, f"El monto cambió a {base.pesos(c.neto)}. Revísalo y aprueba de nuevo.")
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        fila = con.execute(
            """INSERT INTO cobros (obra, corte, estado, detalle, bruto, devolucion, retencion, neto)
               VALUES (?, ?, 'preparado', ?, ?, ?, ?, ?)
               ON CONFLICT (obra, corte) DO UPDATE SET estado='preparado', detalle=excluded.detalle,
                   bruto=excluded.bruto, devolucion=excluded.devolucion, retencion=excluded.retencion,
                   neto=excluded.neto WHERE estado IN ('preparado', 'observado') RETURNING id""",
            (codigo, v.plan.corte, c.model_dump_json(), c.bruto, c.devolucion, c.retencion, c.neto)).fetchone()
        if not fila:
            raise HTTPException(409, "Este cobro ya se presentó.")
        _paso(con, fila[0], "preparado", f"Aprobado por {base.pesos(c.neto)}", tel)
    return m.Hecho(mensaje=f"Cobro aprobado por {base.pesos(c.neto)}. Ahora preséntalo a la constructora.")


DICHO = {"preparado": "por presentar", "presentado": "presentado", "observado": "con observación",
         "aprobado": "aprobado por la constructora", "facturado": "facturado", "pagado": "pagado"}


def estado_cobro(tel: str, id: int, d: m.EstadoEntrada) -> m.Hecho:
    with db.conexion() as con:
        con.execute("BEGIN IMMEDIATE")
        c = con.execute(
            """SELECT * FROM cobros WHERE id=? AND obra IN
               (SELECT obra FROM equipo WHERE telefono=? AND rol='responsable')""", (id, tel)).fetchone()
        if not c:
            raise HTTPException(404, "No encontramos ese cobro")
        if d.deshacer:
            pasos = [f[0] for f in con.execute(
                "SELECT estado FROM cobro_historial WHERE cobro=? ORDER BY rowid DESC LIMIT 2", (id,))]
            if len(pasos) < 2 or pasos[1] != d.estado:
                raise HTTPException(409, "Ese paso ya no se puede deshacer.")
        elif d.estado not in datos.SIGUIENTES[c["estado"]]:
            raise HTTPException(409, f"El cobro está {DICHO[c['estado']]}. Ese paso no corresponde ahora.")
        if d.lote and f'"lote":"{d.lote}"' not in c["detalle"]:
            raise HTTPException(404, "Ese departamento no está en el cobro")
        if d.estado == "observado" and not d.deshacer and not d.nota.strip():
            raise HTTPException(422, "Escribe qué observó la constructora.")
        con.execute("UPDATE cobros SET estado=? WHERE id=?", (d.estado, id))
        _paso(con, id, d.estado, "Se deshizo el paso anterior" if d.deshacer else d.nota.strip(), tel, d.lote)
    return m.Hecho(mensaje=f"El cobro quedó {DICHO[d.estado]}.")
