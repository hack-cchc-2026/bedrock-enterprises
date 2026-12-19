#!/bin/bash
# Levanta el bot en http://localhost:8000
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# Instala lo que falte (si ya está todo, termina en un par de segundos)
./.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
./.venv/bin/uvicorn app.main:app --port 8000
