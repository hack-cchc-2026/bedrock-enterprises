"""Contrato del panel. Los tipos de TypeScript se generan desde aquí: npm run tipos."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

Estado = Literal["pendiente", "ejecucion", "respaldo", "listo", "reconocido", "bloqueado"]
Plazo = Literal["adelantada", "en_plazo", "atencion", "atrasada"]
EstadoCobro = Literal["por_preparar", "preparado", "presentado", "observado", "aprobado", "facturado", "pagado"]


class Sesion(BaseModel):
    nombre: str
    demo: bool
    visita: bool = False  # mira sin entrar: no puede cambiar nada


# --- Inicio ---------------------------------------------------------------
class Accion(BaseModel):
    """ir: abrir `ruta` (relativa a /panel). pedir_foto: obra y lote. resolver: problema."""
    tipo: Literal["ir", "pedir_foto", "resolver"]
    ruta: str | None = None
    obra: str | None = None
    lote: str | None = None
    problema: int | None = None


class Tarea(BaseModel):
    id: str
    tipo: Literal["respaldo", "cobro", "atraso", "problema", "bloqueo", "gasto"]
    tono: Estado
    titulo: str
    consecuencia: str
    boton: str
    accion: Accion


class Casilla(BaseModel):
    lote: str
    piso: str
    estado: Estado
    pct: int


class ObraBreve(BaseModel):
    codigo: str
    nombre: str
    avance_pct: float
    esperado_pct: float
    plazo: Plazo
    termino: date
    fecha_corte: date
    listo: int
    departamentos: list[Casilla]


class Cifras(BaseModel):
    listo: int
    trabado: int
    ganancia: int | None
    termino: date | None
    avance: float


class ObraViva(BaseModel):
    codigo: str
    nombre: str
    corto: str
    plazo: Plazo
    fecha_corte: date
    contrato: date
    departamentos: list[Casilla]
    cifras: Cifras


class Paso(BaseModel):
    """Lo anota el código que lo hizo, cuando lo hizo."""
    clave: str
    titulo: str
    detalle: str
    en: str


class Suceso(BaseModel):
    id: str
    obra: str
    corto: str
    creado_en: str
    quien: str
    texto: str
    via: Literal["texto", "audio", "foto", "panel"]
    foto: str | None
    pasos: list[Paso]
    tono: Literal["buena", "mala", "duda", "freno"] | None
    titulo: str
    lotes: list[str]
    plata: int | None
    antes: Cifras
    despues: Cifras | None
    edificio: list[tuple[str, Estado, int]]  # cómo estaba antes, para poder repetirlo
    conviene: "Recomendacion | None"
    terminado: bool


class Vivo(BaseModel):
    hoy: date
    jefe: str
    obras: list[ObraViva]
    sucesos: list[Suceso]


class Aviso(BaseModel):
    id: str
    texto: str
    creado_en: str


class Actividad(BaseModel):
    """`resultado` dice en palabras qué hizo Catena con el mensaje."""
    id: str
    quien: str
    texto: str
    creado_en: str
    resultado: str
    frenado: bool


class ActividadObra(Actividad):
    codigo: str
    obra: str


class Inicio(BaseModel):
    dueno: str
    hoy: date
    listo: int
    trabado: int
    esperando_pago: int
    pagado: int
    tareas: list[Tarea]
    obras: list[ObraBreve]
    avisos: list[Aviso]
    actividad: list[ActividadObra]


# --- Obra -----------------------------------------------------------------
class Corte(BaseModel):
    nombre: str
    fecha: date


class Etapa(BaseModel):
    nombre: str
    detalle: str
    estado: Literal["hecha", "ahora", "falta"]


class Evidencia(BaseModel):
    id: int
    url: str
    nota: str
    creado_en: str


class Respaldo(BaseModel):
    referencia: str
    revisado_en: str | None


class Mensaje(BaseModel):
    quien: str
    texto: str
    creado_en: str


class Departamento(Casilla):
    m2: float
    vale_neto: int = Field(description="Lo que suma este departamento al cobro del corte")
    motivo: str | None = Field(description="Por qué no se puede trabajar")
    respaldo: Respaldo | None
    evidencias: list[Evidencia]
    ultimo_mensaje: Mensaje | None
    en_cobro: bool = Field(description="Ya quedó dentro de un cobro aprobado: no se puede cambiar")


class LineaEntra(BaseModel):
    lote: str
    m2: float
    bruto: int
    respaldo: str


class LineaFuera(BaseModel):
    lote: str
    m2: float
    pct: int
    estado: Estado
    motivo: str


class Frenado(BaseModel):
    """Algo que se quiso cobrar otra vez y Catena no dejó pasar."""
    lote: str
    bruto: int
    mensaje: Mensaje


class PasoCobro(BaseModel):
    estado: EstadoCobro
    nota: str
    quien: str
    creado_en: str


class Observacion(BaseModel):
    lote: str | None
    nota: str
    respaldo: str | None
    evidencias: list[Evidencia]
    respuesta: str = Field(description="Lista para copiar")


class Cobro(BaseModel):
    """Vista previa mientras id es None. Después de aprobar, el detalle queda congelado."""
    id: int | None
    obra: str
    nombre: str
    constructora: str
    corte: Corte
    estado: EstadoCobro
    siguientes: list[EstadoCobro]
    precio_m2: int
    devolucion_pct: int
    retencion_pct: int
    m2: float
    bruto: int
    devolucion: int
    retencion: int
    neto: int
    trabado: int
    entra: list[LineaEntra]
    fuera: list[LineaFuera]
    frenados: list[Frenado]
    historial: list[PasoCobro]
    observacion: Observacion | None


class CobroAnterior(BaseModel):
    id: int
    obra: str
    nombre: str
    corte: str
    estado: EstadoCobro
    neto: int
    actualizado_en: str


class Cobros(BaseModel):
    listo: int
    esperando_pago: int
    obras: list[Cobro]
    anteriores: list[CobroAnterior]


class Problema(BaseModel):
    id: int
    texto: str
    quien: str
    creado_en: str


class Reportero(BaseModel):
    nombre: str
    oficio: str
    ultimo_en: str


class GastoObra(BaseModel):
    total: int
    cantidad: int


class Evaluacion(BaseModel):
    """Qué significa para esa obra."""
    nivel: Literal["rojo", "amarillo", "verde"]
    titulo: str
    detalle: str


class Dinero(BaseModel):
    """Todo sin IVA, para la obra completa."""
    ingreso: int
    mano_obra: int
    gastado: int = Field(description="Boletas ya registradas")
    por_gastar: int = Field(description="Materiales y gastos diarios que faltan")
    multa: int
    utilidad: int
    margen: float
    plan: int = Field(description="La ganancia que se esperaba al partir")
    plan_margen: float
    dia_parado: int | None


TipoImprevisto = Literal["falta", "renuncia", "refuerzo", "cancha", "material", "parada", "rehacer"]


class Imprevisto(BaseModel):
    id: str
    tipo: TipoImprevisto
    titulo: str
    motivo: str
    desde: date
    hasta: date | None
    dias: int | None = Field(description="Días de trabajo que suma. Negativo es que ahorra")
    plata: int | None = Field(description="Cuánto mueve la ganancia. Negativo es pérdida")
    se_quita: bool
    quien: str | None = Field(description="Quién lo avisó, si llegó por WhatsApp")


class Parametros(BaseModel):
    sabado: bool
    feriados: bool
    gasto_dia: int | None = Field(ge=0, le=50_000_000)
    material_m2: int | None = Field(ge=0, le=1_000_000)


class Estimacion(BaseModel):
    termino: date | None
    desfase: int | None = Field(description="Días corridos contra el contrato. Positivo es atraso")
    dias_plan: int | None
    dias: int | None
    m2_esperado: float
    m2_real: float | None
    m2_usado: float
    dias_con_avance: int
    dinero: Dinero | None
    evaluacion: Evaluacion | None
    faltan: list[str]
    avisos: list[str]
    parametros: Parametros
    imprevistos: list[Imprevisto]


class AntesDespues(BaseModel):
    obra: str
    antes: int
    despues: int
    termino_antes: date
    termino_despues: date


class Recomendacion(BaseModel):
    id: int | None = Field(description="Para aplicarla. Vacío si la tiene que hacer el dueño, como pedir plazo")
    tipo: Literal["mover", "sabado", "plazo"]
    que: str
    corto: str = Field(description="Para la notificación")
    por: str
    mejora: int = Field(description="Cuánto más gana el negocio completo")
    obras: list[AntesDespues]


class FilaAviso(BaseModel):
    nombre: str
    antes: str
    ahora: str
    nota: str


class AvisoDetalle(BaseModel):
    """La página de un aviso. Se abre con su llave, sin sesión, y no da acceso a nada más."""
    obra: str
    codigo: str
    nivel: Literal["rojo", "amarillo", "verde"]
    titulo: str
    quien: str
    original: str
    creado_en: str
    que: list[str]
    significa: str
    numeros: list[FilaAviso]
    conviene: Recomendacion | None
    hacer: list[str]
    anulado: bool
    aplicado: bool
    se_anula: bool
    se_aplica: bool


class Recomendaciones(BaseModel):
    lista: list[Recomendacion]
    comparables: int = Field(description="Cuántas obras tienen todos sus costos anotados")
    nota: str = Field(description="Qué decir cuando no conviene mover nada")


class Simulacion(BaseModel):
    antes: date
    despues: date
    dias: int
    plata: int | None
    utilidad: int | None
    evaluacion: Evaluacion | None


class Integrante(BaseModel):
    id: str
    nombre: str
    oficio: str
    m2_dia: float | None = Field(description="Lo que el dueño espera por día hábil. 0 es que no instala")
    costo: int | None = Field(description="Cuánto se le paga, por día o por m²")
    pago: Literal["dia", "m2"]
    ultimo_en: str | None


class Cuadrilla(BaseModel):
    m2_dia: float
    personas: list[Integrante]


# --- Contrato -------------------------------------------------------------
CampoContrato = Literal["precio_m2", "devolucion_pct", "retencion_pct", "termino", "pago", "multa", "vanos", "materiales"]


class Condicion(BaseModel):
    campo: CampoContrato
    nombre: str
    uso: Literal["cobro", "plazo", "consulta"] = Field(description="«consulta» solo queda anotada")
    valor: str
    dato: str = Field(description="El valor sin formato, para editarlo")
    antes: str | None = Field(description="Lo que decía la versión anterior, si cambió")


class VersionContrato(BaseModel):
    numero: int
    nombre: str
    fecha: date
    motivo: str
    vigente: bool
    total: int
    condiciones: list[Condicion]


class Contrato(BaseModel):
    m2: float
    departamentos: int
    versiones: list[VersionContrato]


class Obra(BaseModel):
    codigo: str
    nombre: str
    descripcion: str
    constructora: str
    hoy: date
    inicio: date
    termino: date
    avance_pct: float
    esperado_pct: float
    plazo: Plazo
    meta_dia_m2: float
    faltan_m2: float
    corte: Corte
    maestro: str = Field(description="A quién se le pide la foto")
    tiene_plano: bool
    etapas: list[Etapa]
    departamentos: list[Departamento]
    cobro: Cobro
    problemas: list[Problema]
    reportaron_hoy: list[Reportero]
    actividad: list[Actividad]
    gastos: GastoObra
    contrato: Contrato
    estimacion: Estimacion
    cuadrilla: Cuadrilla


# --- Gastos ---------------------------------------------------------------
class Boleta(BaseModel):
    id: int
    comercio: str
    folio: str | None
    fecha: str
    total: int | None
    categoria: str
    obra: str | None
    quien: str
    foto: str | None
    dictado: str | None
    repetida_de: int | None


class TotalPor(BaseModel):
    clave: str
    nombre: str
    total: int
    cantidad: int


class OpcionObra(BaseModel):
    codigo: str
    nombre: str


class Gastos(BaseModel):
    total: int
    sin_obra: int
    repetidas: int
    por_obra: list[TotalPor]
    por_categoria: list[TotalPor]
    boletas: list[Boleta]
    obras: list[OpcionObra]


# --- Acciones -------------------------------------------------------------
class Hecho(BaseModel):
    mensaje: str


class RespaldoEntrada(BaseModel):
    tipo: Literal["foto", "acta", "libro de obra", "en terreno"] = "foto"
    referencia: str = Field("", max_length=120)  # obligatoria si no es la foto: número de acta, folio o quién lo vio
    quitar: bool = False


class CorregirEntrada(BaseModel):
    porcentaje: int = Field(ge=0, le=100)


class BloquearEntrada(BaseModel):
    bloqueado: bool
    motivo: str = Field("", max_length=200)


class ResolverEntrada(BaseModel):
    resuelto: bool = True


class CambioEntrada(BaseModel):
    campo: CampoContrato
    valor: str = Field(min_length=1, max_length=160)
    motivo: str = Field(min_length=3, max_length=200)


class RendimientoEntrada(BaseModel):
    m2_dia: float | None = Field(ge=0, le=100, description="Vacío lo deja sin definir")
    costo: int | None = Field(ge=0, le=10_000_000)
    pago: Literal["dia", "m2"] = "dia"


class ImprevistoEntrada(BaseModel):
    tipo: TipoImprevisto
    persona: str | None = None
    nombre: str = Field("", max_length=60)
    lotes: list[str] = Field([], max_length=200)
    desde: date
    hasta: date | None = None
    m2: float | None = Field(None, gt=0, le=10_000)
    costo: int | None = Field(None, ge=0, le=10_000_000)
    motivo: str = Field("", max_length=200)


class GastoEntrada(BaseModel):
    obra: str | None


class AnularEntrada(BaseModel):
    anular: bool = True


class AprobarEntrada(BaseModel):
    neto: int = Field(description="El monto que el dueño vio al confirmar. Si cambió, se rechaza.")


class EstadoEntrada(BaseModel):
    estado: EstadoCobro
    nota: str = Field("", max_length=500)
    lote: str | None = None
    deshacer: bool = False


# --- Demo -----------------------------------------------------------------
class MensajeChat(BaseModel):
    id: str
    direccion: Literal["entrada", "salida"]
    tipo: str
    texto: str
    foto: str | None
    creado_en: str
    quien: str | None = Field(None, description="Solo en el chat del equipo")


class Chat(BaseModel):
    lectura: Literal["claude", "reglas"]
    luis: list[MensajeChat]
    juan: list[MensajeChat]
    equipo: list[MensajeChat]


class PasoDia(BaseModel):
    """Un paso del día simulado. El guion está en demo_dia.json."""
    n: int
    hora: str
    quien: str
    via: Literal["texto", "audio", "foto", "boleta", "panel", "cierre"]
    texto: str
    idea: str
    obra: str
    chat: Literal["luis", "juan", "equipo"]


class Dia(BaseModel):
    total: int
    hecho: PasoDia | None
    siguiente: PasoDia | None


class MensajeEntrada(BaseModel):
    como: Literal["luis", "juan"]
    texto: str = Field(min_length=1, max_length=1000)


Vivo.model_rebuild()
