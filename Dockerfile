# Todo Katena en un solo servicio: bot de WhatsApp, API y panel. Se construye desde la raíz del repo.
FROM python:3.12-slim
WORKDIR /app
COPY bot-whatsapp/requirements-nube.txt .
RUN pip install --no-cache-dir -r requirements-nube.txt
COPY bot-whatsapp/app ./app
COPY bot-whatsapp/ejemplos ./ejemplos
COPY bot-whatsapp/evaluacion ./evaluacion
COPY bot-whatsapp/panel_web/dist ./panel_web/dist
# Los datos viven en /data: ahí va montado el volumen. Los audios se transcriben afuera (Groq), sin Whisper local.
ENV DB_PATH=/data/boletas.db ARCHIVOS_DIR=/data/archivos \
    TRANSCRIPCION=api TRANSCRIPCION_API_URL=https://api.groq.com/openai/v1 TRANSCRIPCION_MODELO=whisper-large-v3-turbo
RUN mkdir -p /data
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*' --no-access-log"]
