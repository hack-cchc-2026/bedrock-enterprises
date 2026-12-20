"""Qué conviene hacer con todas las obras a la vez. Sin base de datos y sin IA.

Prueba movimientos reales (llevar gente de una obra a otra, trabajar sábados, pedir plazo), vuelve a
calcular las obras que toca cada uno y los ordena por lo que gana el negocio completo. Como se suma la
plata de todas, una obra chica no justifica un movimiento que le hace daño a una grande.
"""
from dataclasses import dataclass, replace
from datetime import date, timedelta

from . import motor

UN_DIA = timedelta(1)
DURACIONES = (2, 3, 5, 10)  # días de trabajo que se prueban, además de lo que dure la detención
VALE = .03                  # bajo esta parte de lo que deja el negocio, no vale la pena mover gente
RECARGO_SABADO = .5         # hora extra


@dataclass(frozen=True)
class Medida:
    tipo: str                       # mover, sabado, plazo
    obra: str                       # a la que ayuda
    mejora: int                     # plata para el negocio completo
    antes: dict                     # código → Resultado
    despues: dict
    origen: str | None = None
    personas: tuple = ()
    desde: date | None = None
    hasta: date | None = None
    dias: int = 0


def _dias_trabajo(o: motor.Obra, desde: date, cuantos: int) -> list[date]:
    dias, d = [], desde
    while len(dias) < cuantos and (d - desde).days < 120:
        if motor.se_trabaja(o, d):
            dias.append(d)
        d += UN_DIA
    return dias


def _detencion(o: motor.Obra, desde: date) -> int:
    """Cuántos días de trabajo seguidos, desde `desde`, la cuadrilla no tiene dónde avanzar."""
    n = 0
    for d in _dias_trabajo(o, desde, 20):
        if motor._disponibles(o, o.imprevistos, d, o.quedan):
            break
        n += 1
    return n


def _mover(obras, factores, base, origen, destino, gente, dias) -> Medida | None:
    a, b = obras[origen], obras[destino]
    fuera = tuple(motor.Imprevisto(f"sale-{p.id}", "falta", dias[0], dias[-1], p.id) for p in gente)
    entra = tuple(motor.Imprevisto(f"entra-{p.id}", "refuerzo", dias[0], dias[-1], None, m2=p.m2, costo=p.costo, pago=p.pago)
                  for p in gente)
    ra = motor.correr(a, a.imprevistos + fuera, factores[origen])
    rb = motor.correr(b, b.imprevistos + entra, factores[destino])
    if not ra or not rb:
        return None
    # La plata no lo es todo: atrasar más una entrega daña la relación con esa constructora
    if ra.atraso > max(0, base[origen].atraso):
        return None
    mejora = ra.utilidad + rb.utilidad - base[origen].utilidad - base[destino].utilidad
    return Medida("mover", destino, mejora, {origen: base[origen], destino: base[destino]}, {origen: ra, destino: rb},
                  origen, tuple(p.id for p in gente), dias[0], dias[-1], len(dias))


def _sabado(codigo, o, factor, r) -> Medida | None:
    if o.sabado:
        return None
    n = motor.correr(replace(o, sabado=True), o.imprevistos, factor)
    if not n or n.atraso >= r.atraso:
        return None
    # Solo los sábados que faltan, y con recargo para quien va por día
    sabados, d = 0, o.ultimo + UN_DIA
    while d <= n.termino:
        sabados += d.weekday() == 5
        d += UN_DIA
    extra = round(sabados * RECARGO_SABADO * sum(p.costo for p in o.personas if p.pago == "dia"))
    n = replace(n, mano_obra=n.mano_obra + extra, utilidad=n.utilidad - extra)
    return Medida("sabado", codigo, n.utilidad - r.utilidad, {codigo: r}, {codigo: n}, dias=sabados)


def _plazo(codigo, o, factor, r) -> Medida | None:
    """Los días que se perdieron por zonas no entregadas o la obra detenida se pueden pedir."""
    suyos = tuple(e for e in o.imprevistos if e.tipo in ("cancha", "parada"))
    if not suyos or r.multa <= 0:
        return None
    sin = motor.correr(o, tuple(e for e in o.imprevistos if e not in suyos), factor)
    dias = (r.termino - sin.termino).days if sin else 0
    if dias <= 0:
        return None
    n = motor.correr(replace(o, termino=o.termino + dias * UN_DIA), o.imprevistos, factor)
    return Medida("plazo", codigo, n.utilidad - r.utilidad, {codigo: r}, {codigo: n}, dias=dias)


def optimizar(obras: dict[str, motor.Obra], foco: str | None = None) -> list[Medida]:
    """De la mejor a la peor. Con `foco`, solo lo que ayuda a esa obra o aprovecha a su gente parada."""
    factores = {c: motor.estimar(o).factor for c, o in obras.items()}
    base = {c: motor.correr(o, o.imprevistos, factores[c]) for c, o in obras.items()}
    vivas = {c: o for c, o in obras.items() if base[c] and sum(o.quedan.values()) > 1e-6}
    salida = []
    for origen, a in vivas.items():
        manana = a.hoy + UN_DIA  # nadie se cambia hoy mismo
        parados = _detencion(a, manana)
        ocupados = {e.persona for e in a.imprevistos if e.tipo in ("falta", "renuncia")
                    and (e.hasta is None or e.hasta >= manana)}
        instalan = [p for p in a.personas if p.m2 > 0 and p.id not in ocupados]
        if not instalan:
            continue
        grupos = [(p,) for p in instalan] + ([tuple(instalan)] if len(instalan) > 1 else [])
        for destino, b in vivas.items():
            if destino == origen or (foco and foco not in (origen, destino)) or _detencion(b, manana):
                continue
            for cuantos in sorted({parados} if parados else set(DURACIONES)):
                dias = _dias_trabajo(b, manana, cuantos)
                if len(dias) < cuantos:
                    continue
                for g in grupos:
                    if not parados and len(g) == len(instalan):
                        continue  # no se deja botada una obra que puede avanzar
                    if m := _mover(obras, factores, base, origen, destino, g, dias):
                        salida.append(m)
    for c, o in vivas.items():
        if foco in (None, c):
            salida += [m for m in (_sabado(c, o, factores[c], base[c]), _plazo(c, o, factores[c], base[c])) if m]
    return sorted((m for m in salida if m.mejora > 0), key=lambda m: (-m.mejora, len(m.personas), m.dias))


def vale_la_pena(m: Medida, planes: dict[str, int]) -> bool:
    return m.mejora >= VALE * max(1, sum(x for x in planes.values() if x > 0))


def mejores(medidas: list[Medida], cuantas=3) -> list[Medida]:
    """Una por tipo y obra: no repite el mismo movimiento con un día más o un día menos."""
    vistas, salida = set(), []
    for m in medidas:
        # Una persona se puede mover a un solo lugar
        claves = {("gente", p) for p in m.personas} or {(m.tipo, m.obra)}
        if m.tipo == "mover":
            claves.add(("ruta", m.origen, m.obra))
        if not claves & vistas:
            vistas |= claves
            salida.append(m)
    return salida[:cuantas]
