"""Motor de estimación: de imprevistos a días, y de días a plata. Sin base de datos y sin IA.

Avanza día por día. En cada uno mira si se trabaja, quién está, qué zonas hay disponibles, cuánto
se instala y cuánto cuesta. Para saber qué costó un imprevisto, calcula la obra con él y sin él.
"""
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

UN_DIA = timedelta(1)
TOPE = 1500  # días: si no termina antes, no hay estimación
SIGUEN = {"renuncia", "refuerzo"}  # sin fecha de término duran hasta el final


# --- Calendario de Chile --------------------------------------------------
def _pascua(a: int) -> date:
    b, c = a // 100, a % 100
    h = (19 * (a % 19) + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    x = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    n = h + x - 7 * ((a % 19 + 11 * h + 22 * x) // 451) + 114
    return date(a, n // 31, n % 31 + 1)


def _al_lunes(d: date) -> date:
    """San Pedro y Encuentro de Dos Mundos se corren al lunes."""
    return d - d.weekday() * UN_DIA if d.weekday() in (1, 2, 3) else d + 3 * UN_DIA if d.weekday() == 4 else d


def feriados(a: int) -> set[date]:
    """Nacionales, según las leyes vigentes. No incluye regionales ni elecciones."""
    fijos = {date(a, mes, dia) for mes, dia in (
        (1, 1), (5, 1), (5, 21), (7, 16), (8, 15), (9, 18), (9, 19), (11, 1), (12, 8), (12, 25))}
    fijos |= {_pascua(a) - 2 * UN_DIA, _pascua(a) - UN_DIA, date(a, 6, 20 if a % 4 == 0 else 21),
              _al_lunes(date(a, 6, 29)), _al_lunes(date(a, 10, 12))}
    evangelicas = date(a, 10, 31)
    fijos.add(evangelicas + {1: -4, 2: 2}.get(evangelicas.weekday(), 0) * UN_DIA)
    if date(a, 9, 17).weekday() in (0, 4):
        fijos.add(date(a, 9, 17))
    if date(a, 9, 20).weekday() == 4:
        fijos.add(date(a, 9, 20))
    return fijos


# --- Datos de entrada -----------------------------------------------------
@dataclass(frozen=True)
class Persona:
    id: str
    m2: float             # m² por día que espera el dueño
    costo: int = 0        # por día o por m², según `pago`
    pago: str = "dia"


@dataclass(frozen=True)
class Imprevisto:
    id: str
    tipo: str             # falta, renuncia, refuerzo, cancha, material, parada, rehacer
    desde: date
    hasta: date | None = None
    persona: str | None = None
    lotes: frozenset = frozenset()
    m2: float = 0
    costo: int = 0
    pago: str = "dia"     # solo en refuerzo

    def activo(self, d: date, hoy: date) -> bool:
        # Si nadie sabe cuándo termina, se cuenta hasta hoy: no se inventan días futuros
        fin = self.hasta or (date.max if self.tipo in SIGUEN else hoy)
        return self.desde <= d <= fin


@dataclass(frozen=True)
class Obra:
    inicio: date
    termino: date         # el del contrato
    hoy: date
    quedan: dict          # lote → m² por instalar
    hecho: float
    ingreso: int          # total del contrato, sin IVA
    personas: tuple
    imprevistos: tuple = ()
    con_avance: frozenset = frozenset()
    sabado: bool = False
    feriados: bool = True
    gasto_dia: int = 0    # traslado, herramientas
    material_m2: int = 0
    multa_mil: float = 0  # por mil del contrato, por día corrido de atraso
    gastado: int = 0      # boletas
    peso: int = 5         # cuántos días de trabajo vale lo que espera el dueño frente a lo medido

    @property
    def ultimo(self) -> date:
        """Último día que ya cuenta como pasado. Hoy entra solo si ya anotaron avance."""
        return self.hoy if self.hoy in self.con_avance else self.hoy - UN_DIA


@dataclass
class Resultado:
    termino: date
    dias: int             # días de trabajo de toda la obra
    atraso: int           # días corridos contra el contrato
    mano_obra: int
    otros: int
    material: int         # lo que falta comprar
    multa: int
    utilidad: int


@dataclass
class Estimacion:
    ahora: Resultado | None
    factor: float         # cuánto rinden de verdad frente a lo esperado
    esperado_dia: float
    real_dia: float | None
    usado_dia: float
    impactos: dict = field(default_factory=dict)   # id → (días de trabajo, plata)
    dia_parado: int | None = None


def se_trabaja(o: Obra, d: date) -> bool:
    if d in o.con_avance:
        return True
    if d.weekday() == 6 or (d.weekday() == 5 and not o.sabado):
        return False
    return not (o.feriados and d in feriados(d.year))


def _presentes(o: Obra, eventos, d) -> list[Persona]:
    activos = [e for e in eventos if e.activo(d, o.hoy)]
    fuera = {e.persona for e in activos if e.tipo in ("falta", "renuncia")}
    return [p for p in o.personas if p.id not in fuera] + [
        Persona(e.id, e.m2, e.costo, e.pago) for e in activos if e.tipo == "refuerzo"]


def _disponibles(o: Obra, eventos, d, quedan) -> list[str]:
    activos = [e for e in eventos if e.activo(d, o.hoy)]
    if any(e.tipo in ("parada", "material") for e in activos):
        return []
    cerrados = {x for e in activos if e.tipo == "cancha" for x in e.lotes}
    return [x for x, m2 in quedan.items() if m2 > 1e-6 and x not in cerrados]


def _pasado(o: Obra, eventos):
    """Días trabajados, m² que se esperaban y pago por día hasta el último día que ya pasó."""
    dias, capacidad, pago, d = 0, 0.0, 0, o.inicio
    while d <= o.ultimo:
        if se_trabaja(o, d):
            dias += 1
            gente = _presentes(o, eventos, d)
            pago += sum(p.costo for p in gente if p.pago == "dia")
            # Si ese día anotaron avance, algo se pudo trabajar
            if d in o.con_avance or _disponibles(o, eventos, d, o.quedan):
                capacidad += sum(p.m2 for p in gente)
        d += UN_DIA
    return dias, capacidad, pago


def _pago_m2(gente, m2) -> float:
    total = sum(p.m2 for p in gente)
    return sum(p.costo * m2 * p.m2 / total for p in gente if p.pago == "m2") if total else 0


def correr(o: Obra, eventos, factor: float) -> Resultado | None:
    dias, capacidad, pago = _pasado(o, eventos)
    quedan = dict(o.quedan)
    # Sin un imprevisto que ya pasó, esos días se habría instalado algo
    ganado = max(0.0, (capacidad - _pasado(o, o.imprevistos)[1]) * factor)
    for lote in quedan:
        usa = min(ganado, quedan[lote])
        quedan[lote], ganado = quedan[lote] - usa, ganado - usa
    rehacer = sum(e.m2 for e in eventos if e.tipo == "rehacer")
    if rehacer:
        quedan["rehacer"] = rehacer
    material = o.material_m2 * (sum(o.quedan.values()) + rehacer)
    pago += _pago_m2(o.personas, o.hecho + sum(o.quedan.values()) - sum(quedan.values()) + rehacer)

    d, futuros = o.ultimo, 0
    for _ in range(TOPE):
        if sum(quedan.values()) <= 1e-6:
            break
        d += UN_DIA
        if not se_trabaja(o, d):
            continue
        futuros += 1
        gente = _presentes(o, eventos, d)
        pago += sum(p.costo for p in gente if p.pago == "dia")
        puede = sum(p.m2 for p in gente) * factor
        hoy = 0.0
        for lote in _disponibles(o, eventos, d, quedan):
            usa = min(puede - hoy, quedan[lote])
            quedan[lote] -= usa
            hoy += usa
        pago += _pago_m2(gente, hoy)
    else:
        return None
    atraso = (d - o.termino).days
    multa = round(max(0, atraso) * o.multa_mil / 1000 * o.ingreso)
    # Lo gastado en traslado y herramientas hasta hoy ya está en las boletas
    otros = o.gasto_dia * futuros
    pago, material = round(pago), round(material)
    return Resultado(d, dias + futuros, atraso, pago, otros, material, multa,
                     o.ingreso - pago - otros - material - multa - o.gastado)


def estimar(o: Obra) -> Estimacion:
    dias, capacidad, _ = _pasado(o, o.imprevistos)
    # Mientras más días medidos, más pesa lo real y menos lo que esperaba el dueño
    medido = o.hecho / capacidad if capacidad and o.hecho > 0 else 1
    factor = min(2, max(.1, (o.peso + dias * medido) / (o.peso + dias))) if capacidad else 1
    esperado = sum(p.m2 for p in _presentes(o, o.imprevistos, o.ultimo + UN_DIA))
    e = Estimacion(correr(o, o.imprevistos, factor), factor, esperado,
                   o.hecho / dias if dias and o.hecho > 0 else None, esperado * factor)
    if not e.ahora:
        return e
    for x in o.imprevistos:
        sin = correr(o, tuple(y for y in o.imprevistos if y.id != x.id), factor)
        if sin:
            e.impactos[x.id] = (e.ahora.dias - sin.dias, e.ahora.utilidad - sin.utilidad)
    if sum(o.quedan.values()) > 0:
        # El próximo día en que sí se podría avanzar: uno ya parado no cuesta más por pararlo de nuevo
        d, tope = o.ultimo + UN_DIA, o.ultimo + 400 * UN_DIA
        while d < tope and not (se_trabaja(o, d) and _disponibles(o, o.imprevistos, d, o.quedan)):
            d += UN_DIA
        parado = correr(o, (*o.imprevistos, Imprevisto("parado", "parada", d, d)), factor)
        e.dia_parado = e.ahora.utilidad - parado.utilidad if parado else None
    return e


def plan(o: Obra, total: dict, ingreso: int, termino: date, multa_mil: float) -> Resultado | None:
    """La obra como se pensó al partir: contrato original, cuadrilla completa y sin imprevistos."""
    return correr(replace(o, hoy=o.inicio, quedan=total, hecho=0, imprevistos=(), con_avance=frozenset(), gastado=0,
                          ingreso=ingreso, termino=termino, multa_mil=multa_mil), (), 1)
