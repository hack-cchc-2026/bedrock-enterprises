# Levanta el bot en http://localhost:8000 (Windows / PowerShell)
# Uso:  powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) {
    python -m venv .venv
}
# Instala lo que falte (si ya está todo, termina en un par de segundos)
.\.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
