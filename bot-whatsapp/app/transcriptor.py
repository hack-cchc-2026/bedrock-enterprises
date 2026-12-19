"""Convierte un audio de WhatsApp (nota de voz .ogg/opus) en texto.

Claude no escucha audio, así que primero se transcribe con Whisper y después
se le pasa el texto a Claude. Dos modos (variable TRANSCRIPCION en el .env):

  local -> faster-whisper corriendo en este computador. Gratis, sin API key.
           La primera vez descarga el modelo (~480 MB para "small").
  api   -> cualquier API compatible con OpenAI /audio/transcriptions
           (OpenAI, Groq, etc.). Necesita TRANSCRIPCION_API_KEY.
  off   -> no se aceptan audios.
"""
import asyncio
import logging
import os
import tempfile
import threading

import httpx

from . import config

log = logging.getLogger(__name__)

_modelo = None
_candado = threading.Lock()


class TranscripcionNoDisponible(Exception):
    pass


def _cargar_modelo_local():
    """Carga el modelo una sola vez (es pesado) y lo reutiliza."""
    global _modelo
    with _candado:
        if _modelo is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as e:  # pragma: no cover - depende de la instalación
                raise TranscripcionNoDisponible(
                    "Falta instalar faster-whisper: .venv/bin/pip install -r requirements.txt"
                ) from e
            log.info("Cargando modelo Whisper '%s' (la primera vez se descarga)…", config.WHISPER_MODELO)
            _modelo = WhisperModel(config.WHISPER_MODELO, device="cpu", compute_type="int8")
            log.info("Modelo Whisper listo")
    return _modelo


def precargar_en_segundo_plano():
    """Se llama al arrancar el servidor para que el primer audio no espere la descarga."""
    if config.TRANSCRIPCION == "local":
        threading.Thread(target=_precargar_seguro, daemon=True).start()


def _precargar_seguro():
    try:
        _cargar_modelo_local()
    except Exception:
        log.exception("No se pudo cargar Whisper local")


def _transcribir_local(contenido: bytes, extension: str) -> str:
    modelo = _cargar_modelo_local()
    with tempfile.NamedTemporaryFile(suffix=f".{extension}", delete=False) as f:
        f.write(contenido)
        ruta = f.name
    try:
        segmentos, _info = modelo.transcribe(
            ruta,
            language="es",
            vad_filter=True,  # corta silencios y ruido de fondo (obras, autos)
            initial_prompt="Compra de materiales de construcción en Chile. Precios en pesos chilenos.",
        )
        return " ".join(s.text.strip() for s in segmentos).strip()
    finally:
        os.unlink(ruta)


async def _transcribir_api(contenido: bytes, mime: str, extension: str) -> str:
    if not config.TRANSCRIPCION_API_KEY:
        raise TranscripcionNoDisponible("Falta TRANSCRIPCION_API_KEY en el .env")
    async with httpx.AsyncClient(timeout=120) as cliente:
        r = await cliente.post(
            f"{config.TRANSCRIPCION_API_URL.rstrip('/')}/audio/transcriptions",
            headers={"Authorization": f"Bearer {config.TRANSCRIPCION_API_KEY}"},
            files={"file": (f"audio.{extension}", contenido, mime)},
            data={"model": config.TRANSCRIPCION_MODELO, "language": "es"},
        )
        r.raise_for_status()
        return r.json().get("text", "").strip()


def extension_audio(mime: str) -> str:
    mime = mime.split(";")[0].strip().lower()
    return {
        "audio/ogg": "ogg", "audio/opus": "ogg", "audio/mpeg": "mp3", "audio/mp4": "m4a",
        "audio/aac": "aac", "audio/amr": "amr", "audio/wav": "wav", "audio/x-wav": "wav",
    }.get(mime, "ogg")


async def transcribir(contenido: bytes, mime: str) -> str:
    ext = extension_audio(mime)
    if config.TRANSCRIPCION == "local":
        # Whisper usa harta CPU: se corre en otro hilo para no bloquear el servidor
        return await asyncio.to_thread(_transcribir_local, contenido, ext)
    if config.TRANSCRIPCION == "api":
        return await _transcribir_api(contenido, mime, ext)
    raise TranscripcionNoDisponible("La transcripción de audios está desactivada (TRANSCRIPCION=off)")
