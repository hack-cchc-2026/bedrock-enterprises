"""Configuración leída desde variables de entorno (archivo .env)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _lista(valor: str) -> set[str]:
    return {x.strip().lstrip("+") for x in valor.split(",") if x.strip()}


# --- WhatsApp Cloud API (Meta) ---
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v26.0")
GRAPH_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

# --- Claude (Anthropic) ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")

# --- Audios (Claude no escucha: se transcriben antes con Whisper) ---
TRANSCRIPCION = os.getenv("TRANSCRIPCION", "local").strip().lower()  # local | api | off
WHISPER_MODELO = os.getenv("WHISPER_MODELO", "small")  # tiny | base | small | medium
TRANSCRIPCION_API_URL = os.getenv("TRANSCRIPCION_API_URL", "https://api.openai.com/v1")
TRANSCRIPCION_API_KEY = os.getenv("TRANSCRIPCION_API_KEY", "")
TRANSCRIPCION_MODELO = os.getenv("TRANSCRIPCION_MODELO", "whisper-1")

# --- App ---
DB_PATH = os.getenv("DB_PATH", "boletas.db")
ARCHIVOS_DIR = os.getenv("ARCHIVOS_DIR", "archivos")  # aquí se guardan las fotos
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")  # protege /export.csv
# Si se llena, solo estos números pueden usar el bot (formato 569XXXXXXXX, separados por coma)
NUMEROS_PERMITIDOS = _lista(os.getenv("NUMEROS_PERMITIDOS", ""))
# Dirección pública, sin / al final. En Railway se conoce sola.
PANEL_URL = (os.getenv("PANEL_URL") or (
    f"https://{os.environ['RAILWAY_PUBLIC_DOMAIN']}" if os.getenv("RAILWAY_PUBLIC_DOMAIN") else "")).rstrip("/")
