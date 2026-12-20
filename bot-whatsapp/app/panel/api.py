"""Rutas de /panel. Cada una revisa en el servidor que la obra sea del dueño que entró."""
import asyncio
import hashlib
import mimetypes
import re
import time
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from pydantic import BaseModel

from . import acceso, acciones, avisos, contrato, datos, demo, estimacion, proceso, push, recomendar
from . import modelos as m

DIST = Path(__file__).resolve().parents[2] / "panel_web" / "dist"

Dueno = Annotated[str, Depends(acceso.dueno)]


def encabezado(x_panel: Annotated[str | None, Header()] = None):
    if x_panel != "1":  # otro sitio no puede mandarlo sin permiso CORS
        raise HTTPException(403, "Falta el encabezado del panel")


def solo_demo():
    if not demo.activa():
        raise HTTPException(404)


api = APIRouter(prefix="/panel/api", tags=["panel"])
ACCION = [Depends(encabezado)]
DEMO = [Depends(solo_demo)]


def con_etag(request: Request, modelo: BaseModel) -> Response:
    cuerpo = modelo.model_dump_json().encode()
    etag = f'"{hashlib.sha256(cuerpo).hexdigest()[:20]}"'
    encabezados = {"ETag": etag, "Cache-Control": "private, no-cache"}
    # Cloudflare puede devolver el ETag como débil (W/"…")
    if etag in request.headers.get("if-none-match", ""):
        return Response(status_code=304, headers=encabezados)
    return Response(cuerpo, media_type="application/json", headers=encabezados)


@api.get("/sesion", response_model=m.Sesion)
def sesion(request: Request, tel: Dueno):
    return con_etag(request, m.Sesion(nombre=datos.nombre(tel), demo=demo.activa(), visita=getattr(request.state, "visita", False)))


@api.get("/push/clave")
def clave_push(tel: Dueno):
    return {"clave": push.publica()}


@api.post("/push/estado", dependencies=ACCION)
def estado_push(tel: Dueno, destino: push.Destino):
    return {"activo": push.activo(tel, destino.endpoint)}


@api.post("/push/activar", dependencies=ACCION)
def activar_push(tel: Dueno, suscripcion: push.Suscripcion):
    push.guardar(tel, suscripcion)
    return {"ok": True}


@api.post("/push/desactivar", dependencies=ACCION)
def desactivar_push(tel: Dueno, destino: push.Destino):
    push.borrar(tel, destino.endpoint)
    return {"ok": True}


@api.get("/inicio", response_model=m.Inicio)
def inicio(request: Request, tel: Dueno):
    return con_etag(request, datos.inicio(tel))


_vivo: dict[str, tuple[float, m.Vivo]] = {}


@api.get("/vivo", response_model=m.Vivo)
def vivo(request: Request, tel: Dueno):
    """Se pide cada segundo. Con varias pantallas abiertas se calcula una sola vez."""
    cuando, dato = _vivo.get(tel, (0, None))
    if not dato or time.monotonic() - cuando > .7:
        dato = proceso.vivo(tel)
        _vivo[tel] = (time.monotonic(), dato)
    return con_etag(request, dato)


# La llave del enlace reemplaza a la sesión, y solo sirve para ese aviso
@api.get("/avisos/{llave}", response_model=m.AvisoDetalle)
def aviso(request: Request, llave: str):
    return con_etag(request, avisos.leer(llave))


@api.post("/avisos/{llave}/aplicar", response_model=m.Hecho, dependencies=ACCION)
def aplicar_aviso(llave: str):
    return avisos.aplicar(llave)


@api.post("/avisos/{llave}/anular", response_model=m.Hecho, dependencies=ACCION)
def anular_aviso(llave: str):
    return avisos.anular(llave)


@api.get("/recomendaciones", response_model=m.Recomendaciones)
def recomendaciones(request: Request, tel: Dueno):
    return con_etag(request, recomendar.panel(tel))


@api.post("/recomendaciones/{id}/aplicar", response_model=m.Hecho, dependencies=ACCION)
def aplicar_recomendacion(id: int, tel: Dueno):
    recomendar.aplicar(tel, id)
    return m.Hecho(mensaje="Cambio hecho. Las dos obras ya lo tienen en cuenta. Avísale a tu equipo.")


@api.get("/obras/{codigo}", response_model=m.Obra)
def obra(request: Request, codigo: str, tel: Dueno):
    return con_etag(request, datos.obra(tel, codigo))


@api.post("/obras/{codigo}/cuadrilla/{persona}", response_model=m.Hecho, dependencies=ACCION)
def rendimiento(codigo: str, persona: str, datos_: m.RendimientoEntrada, tel: Dueno):
    return acciones.rendimiento(tel, codigo, persona, datos_)


@api.post("/obras/{codigo}/simular", response_model=m.Simulacion, dependencies=ACCION)
def simular(codigo: str, datos_: m.ImprevistoEntrada, tel: Dueno):
    return estimacion.simular(tel, codigo, datos_)


@api.post("/obras/{codigo}/imprevistos", response_model=m.Hecho, dependencies=ACCION)
def imprevisto(codigo: str, datos_: m.ImprevistoEntrada, tel: Dueno):
    return estimacion.anotar(tel, codigo, datos_)


@api.post("/obras/{codigo}/imprevistos/{id}/quitar", response_model=m.Hecho, dependencies=ACCION)
def quitar_imprevisto(codigo: str, id: int, tel: Dueno):
    return estimacion.quitar(tel, codigo, id)


@api.post("/obras/{codigo}/parametros", response_model=m.Hecho, dependencies=ACCION)
def parametros(codigo: str, datos_: m.Parametros, tel: Dueno):
    return estimacion.ajustar(tel, codigo, datos_)


@api.post("/obras/{codigo}/contrato", response_model=m.Hecho, dependencies=ACCION)
def cambiar_contrato(codigo: str, datos_: m.CambioEntrada, tel: Dueno):
    return contrato.cambiar(tel, codigo, datos_)


@api.post("/obras/{codigo}/contrato/{numero}/deshacer", response_model=m.Hecho, dependencies=ACCION)
def deshacer_contrato(codigo: str, numero: int, tel: Dueno):
    return contrato.deshacer(tel, codigo, numero)


@api.get("/cobros", response_model=m.Cobros)
def cobros(request: Request, tel: Dueno):
    return con_etag(request, datos.cobros(tel))


@api.get("/cobros/{obra}", response_model=m.Cobro)
def cobro(request: Request, obra: str, tel: Dueno):
    return con_etag(request, datos.cobro(tel, obra))


@api.get("/gastos", response_model=m.Gastos)
def gastos(request: Request, tel: Dueno):
    return con_etag(request, datos.gastos(tel))


@api.get("/archivo/{id}", response_class=FileResponse)
def archivo(id: str, tel: Dueno):
    ruta = datos.archivo(tel, id)
    tipo = mimetypes.guess_type(ruta)[0] or "application/octet-stream"
    return FileResponse(ruta, media_type=tipo, headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"})


DEPTO = "/obras/{codigo}/departamentos/{lote}"


@api.post(DEPTO + "/respaldo", response_model=m.Hecho, dependencies=ACCION)
async def respaldo(codigo: str, lote: str, datos_: m.RespaldoEntrada, tel: Dueno):
    hecho = await asyncio.to_thread(acciones.respaldo, tel, codigo, lote, datos_)
    if datos_.quitar:
        return hecho
    v = datos.mi_obra(tel, codigo)
    return await acciones.avisar_maestro(hecho, datos.maestro_de(v.plan, lote),
                                         f"Tu jefe revisó el {lote} de {v.corto} y quedó aprobado.")


@api.post(DEPTO + "/corregir", response_model=m.Hecho, dependencies=ACCION)
def corregir(codigo: str, lote: str, datos_: m.CorregirEntrada, tel: Dueno):
    return acciones.corregir(tel, codigo, lote, datos_.porcentaje)


@api.post(DEPTO + "/bloquear", response_model=m.Hecho, dependencies=ACCION)
def bloquear(codigo: str, lote: str, datos_: m.BloquearEntrada, tel: Dueno):
    return acciones.bloquear(tel, codigo, lote, datos_)


@api.post(DEPTO + "/pedir-foto", response_model=m.Hecho, dependencies=ACCION)
async def pedir_foto(codigo: str, lote: str, tel: Dueno):
    return await acciones.pedir_foto(tel, codigo, lote)


async def leer_archivo(request: Request, tope=10 * 1024 * 1024) -> bytes:
    partes, total = [], 0
    async for parte in request.stream():
        total += len(parte)
        if total > tope:
            raise HTTPException(413, "La foto pesa demasiado. El máximo es 10 MB.")
        partes.append(parte)
    return b"".join(partes)


@api.post(DEPTO + "/foto", response_model=m.Hecho, dependencies=ACCION)
async def foto(codigo: str, lote: str, request: Request, tel: Dueno):
    """El archivo va como cuerpo crudo."""
    contenido = await leer_archivo(request)
    return await asyncio.to_thread(acciones.subir_foto, tel, codigo, lote, contenido)


@api.post("/problemas/{id}/resolver", response_model=m.Hecho, dependencies=ACCION)
async def resolver(id: int, datos_: m.ResolverEntrada, tel: Dueno):
    hecho = await asyncio.to_thread(acciones.resolver, tel, id, datos_.resuelto)
    aviso = datos.quien_aviso(id) if datos_.resuelto else None
    if not aviso:
        return hecho
    return await acciones.avisar_maestro(hecho, aviso[0], f"Tu jefe marcó como resuelto: {aviso[1]}.")


@api.post("/gastos/{id}/obra", response_model=m.Hecho, dependencies=ACCION)
def gasto_obra(id: int, datos_: m.GastoEntrada, tel: Dueno):
    return acciones.gasto_obra(tel, id, datos_.obra)


@api.post("/gastos/{id}/anular", response_model=m.Hecho, dependencies=ACCION)
def anular_gasto(id: int, datos_: m.AnularEntrada, tel: Dueno):
    return acciones.anular_gasto(tel, id, datos_.anular)


@api.post("/cobros/{obra}/aprobar", response_model=m.Hecho, dependencies=ACCION)
def aprobar(obra: str, datos_: m.AprobarEntrada, tel: Dueno):
    return acciones.aprobar(tel, obra, datos_.neto)


@api.post("/cobros/{id}/estado", response_model=m.Hecho, dependencies=ACCION)
def estado_cobro(id: int, datos_: m.EstadoEntrada, tel: Dueno):
    return acciones.estado_cobro(tel, id, datos_)


# --- Demo (solo con MODO_DEMO=1) ------------------------------------------
@api.get("/demo/chat", response_model=m.Chat, dependencies=DEMO)
def demo_chat(request: Request, tel: Dueno):
    return con_etag(request, demo.chat(tel))


@api.post("/demo/mensaje", response_model=m.Hecho, dependencies=DEMO + ACCION)
def demo_mensaje(datos_: m.MensajeEntrada, tareas: BackgroundTasks, tel: Dueno):
    return demo.mandar(tareas, datos_.como, texto=datos_.texto)


@api.post("/demo/adjunto", response_model=m.Hecho, dependencies=DEMO + ACCION)
async def demo_adjunto(request: Request, tareas: BackgroundTasks, tel: Dueno,
                       como: Literal["luis", "juan"] = "luis",
                       texto: Annotated[str, Query(max_length=1000)] = ""):
    """Foto o audio como cuerpo crudo, con su Content-Type."""
    contenido = await leer_archivo(request)
    return demo.mandar(tareas, como, texto=texto, contenido=contenido,
                       mime=request.headers.get("content-type", ""))


@api.post("/demo/noticia/{cual}", response_model=m.Hecho, dependencies=DEMO + ACCION)
def demo_noticia(cual: Literal["buena", "mala", "dudosa"], tareas: BackgroundTasks, tel: Dueno):
    return demo.noticia(tareas, cual)


@api.post("/demo/reiniciar", response_model=m.Hecho, dependencies=DEMO + ACCION)
def demo_reiniciar(tel: Dueno):
    return demo.reiniciar()


@api.get("/demo/dia", response_model=m.Dia, dependencies=DEMO)
def demo_dia(request: Request, tel: Dueno):
    return con_etag(request, demo.dia())


@api.post("/demo/dia", response_model=m.Hecho, dependencies=DEMO + ACCION)
async def demo_avanzar(tel: Dueno):
    return await demo.avanzar()


@api.post("/demo/cierre", response_model=m.Hecho, dependencies=DEMO + ACCION)
async def demo_cierre(tel: Dueno):
    return await demo.cierre()


@api.api_route("/{resto:path}", methods=["GET", "POST"], include_in_schema=False)
def api_desconocida(resto: str):
    raise HTTPException(404, "No existe")


# --- Entrada y pantallas --------------------------------------------------
paginas = APIRouter(include_in_schema=False)


@paginas.get("/panel/entrar")
def entrar(request: Request, t: str = "", obra: str = ""):
    tel = acceso.leer(t, "enlace")
    if not tel:
        return RedirectResponse("/panel/?enlace=vencido", 303)
    destino = f"obras/{obra}" if re.fullmatch(r"[a-z][a-z0-9_-]{0,29}", obra) else ""
    r = RedirectResponse(f"/panel/{destino}", 303)
    r.set_cookie("panel", acceso.firmar(tel, "sesion"), max_age=acceso.DURA["sesion"], path="/panel",
                 httponly=True, samesite="lax", secure=request.url.scheme == "https")
    r.headers["Referrer-Policy"] = "no-referrer"
    return r


@paginas.get("/panel")
@paginas.get("/panel/{ruta:path}")
def pantalla(ruta: str = ""):
    pedido = (DIST / ruta).resolve()
    if ruta and pedido.is_relative_to(DIST) and pedido.is_file():
        fijo = ruta.startswith("assets/")  # Vite pone un hash en el nombre
        return FileResponse(pedido, headers={
            "Cache-Control": "public, max-age=31536000, immutable" if fijo else "no-cache"})
    if ruta.startswith("assets/"):
        raise HTTPException(404)
    if not (DIST / "index.html").is_file():
        return HTMLResponse("Faltan las pantallas. Corre npm run build en panel_web.", 503)
    return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
