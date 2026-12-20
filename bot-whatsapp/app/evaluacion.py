"""Qué significa una cifra para esa obra. Sin base de datos y sin IA.

Perder $100.000 no es lo mismo si la obra iba a dejar $200.000 o $5.000.000. Todo se mide contra lo que
la misma obra iba a ganar, lo que se esperaba al partir y cuántos días parados aguanta antes de perder.
"""
from dataclasses import dataclass

# Sobre qué parte de la ganancia de la obra se considera cada cosa. Son criterios nuestros: hay que
# calibrarlos con pymes reales.
GRAVE, IMPORTANTE, NOTORIO = .25, .10, .03
CONSERVA_BIEN, CONSERVA_POCO, MEJOR = .90, .35, 1.10
COLCHON_CORTO = 3  # días parados


@dataclass(frozen=True)
class Cifras:
    ingreso: int
    utilidad: int
    plan: int
    dia_parado: int | None
    desfase: int = 0      # días corridos contra el contrato; positivo es tarde

    @property
    def colchon(self) -> int | None:
        """Cuántos días parados aguanta antes de perder plata."""
        return self.utilidad // self.dia_parado if self.dia_parado and self.dia_parado > 0 and self.utilidad > 0 else None


@dataclass(frozen=True)
class Veredicto:
    nivel: str            # rojo, amarillo, verde
    titulo: str
    detalle: str


def _pct(x: float) -> str:
    n = round(abs(x) * 100)
    return f"{n}%" if n else "menos del 1%"


def _pesos(n: int) -> str:
    return "$" + f"{abs(n):,}".replace(",", ".")


def _dias(n: int) -> str:
    return f"{n} día{'' if n == 1 else 's'}"


def _aguanta(c: Cifras) -> str:
    if c.colchon is None:
        return ""
    if c.colchon == 0:
        return " Un solo día parado más y empiezas a perder plata."
    return f" Aguanta unos {_dias(c.colchon)} de obra parada antes de perder plata."


def obra(c: Cifras) -> Veredicto:
    """Cómo está la obra, sin tener que interpretar la cifra."""
    tarde = f" Terminaría {_dias(c.desfase)} tarde." if c.desfase > 0 else ""
    if c.utilidad < 0:
        return Veredicto("rojo", "Esta obra pierde plata",
                         f"Perdería {_pesos(c.utilidad)}, el {_pct(c.utilidad / c.ingreso)} de lo que vale el contrato."
                         + (f" Al partir iba a dejar {_pesos(c.plan)}." if c.plan > 0 else "") + tarde)
    conserva = c.utilidad / c.plan if c.plan > 0 else None
    corto = c.colchon is not None and c.colchon < COLCHON_CORTO
    if corto or (conserva is not None and conserva < CONSERVA_POCO):
        return Veredicto("rojo", "Está en riesgo", (f"Solo queda el {_pct(conserva)} de la ganancia que esperabas."
                         if conserva is not None and conserva < 1 else "Gana, pero muy poco.") + _aguanta(c) + tarde)
    if conserva is None or conserva >= MEJOR:
        return Veredicto("verde", "Va mejor de lo esperado", (f"Ganaría {_pct(conserva - 1)} más de lo que esperabas."
                         if conserva is not None and conserva < 3 else "Ganaría más de lo que esperabas.") + _aguanta(c) + tarde)
    if conserva >= CONSERVA_BIEN:
        return Veredicto("amarillo" if tarde else "verde", "Va como esperabas" if not tarde else "Gana lo esperado, pero va tarde",
                         f"Mantiene el {_pct(min(conserva, 1))} de la ganancia que esperabas." + _aguanta(c) + tarde)
    return Veredicto("amarillo", "Gana menos de lo esperado",
                     f"Conserva el {_pct(conserva)} de la ganancia que esperabas." + _aguanta(c) + tarde)


def cambio(a: Cifras, d: Cifras) -> Veredicto:
    """Qué tan malo o bueno es pasar de `a` a `d`, en esa obra."""
    dif = d.utilidad - a.utilidad
    # Si ya perdía, se compara con lo que se esperaba ganar, o con un 10% del contrato
    contra = a.utilidad if a.utilidad > 0 else a.plan if a.plan > 0 else max(1, a.ingreso // 10)
    peso = abs(dif) / contra
    pasa_tarde = a.desfase <= 0 < d.desfase
    tarde = f" Además pasa a terminar {_dias(d.desfase)} después de lo pactado." if pasa_tarde else ""
    if dif < 0:
        if a.utilidad >= 0 > d.utilidad:
            return Veredicto("rojo", "Grave", "Con esto la obra deja de ganar y empieza a perder plata." + tarde)
        if a.utilidad < 0:
            return Veredicto("rojo" if peso >= IMPORTANTE else "amarillo", "Grave" if peso >= IMPORTANTE else "Ojo con esto",
                             f"Esta obra ya perdía plata. Ahora perdería {_pesos(dif)} más." + tarde)
        dice = f"Pierdes el {_pct(peso)} de lo que ibas a ganar en esta obra."
        if peso >= GRAVE or (d.colchon is not None and d.colchon < COLCHON_CORTO):
            return Veredicto("rojo", "Grave", dice + tarde + _aguanta(d))
        if peso >= IMPORTANTE or pasa_tarde:
            return Veredicto("amarillo", "Ojo con esto", dice + tarde + _aguanta(d))
        return Veredicto("verde", "No es grave", dice + (" Es poco para el tamaño de esta obra." if peso < NOTORIO else "")
                         + _aguanta(d))
    if dif > 0:
        if a.utilidad < 0 <= d.utilidad:
            return Veredicto("verde", "Muy buena noticia", "La obra deja de perder plata y pasa a ganar.")
        if a.utilidad < 0:
            return Veredicto("amarillo", "Ayuda, pero no alcanza",
                             f"Perdería {_pesos(dif)} menos. Todavía perdería {_pesos(d.utilidad)}.")
        dice = f"Ganarías un {_pct(peso)} más en esta obra."
        return Veredicto("verde", "Muy buena noticia" if peso >= GRAVE else "Buena noticia",
                         dice + (" Es un cambio chico para esta obra." if peso < NOTORIO else "") + _aguanta(d))
    if d.desfase > a.desfase:
        return Veredicto("amarillo" if pasa_tarde else "verde", "Ojo con la fecha" if pasa_tarde else "No es grave",
                         "No te cuesta plata, pero la obra termina después." + tarde)
    return Veredicto("verde", "Sin problema", "No cambia lo que ganas ni la fecha de término.")


def en_el_negocio(utilidad: int, otras: list[int]) -> str:
    """Cuánto pesa esta obra entre todas las del dueño."""
    if not otras:
        return ""
    ganan = sum(x for x in otras if x > 0)
    if utilidad < 0:
        return f"Se come el {_pct(utilidad / ganan)} de lo que ganan tus otras obras." if ganan else ""
    total = ganan + utilidad
    if not total:
        return ""
    parte = utilidad / total
    return f"Aporta el {_pct(parte)} de lo que ganas entre tus obras." + (" Es la que más te deja." if utilidad > max(otras) else "")
