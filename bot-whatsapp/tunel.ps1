# Abre una URL pública https://....trycloudflare.com que apunta a localhost:8000 (Windows / PowerShell)
# Uso:  powershell -ExecutionPolicy Bypass -File .\tunel.ps1
if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    winget install --id Cloudflare.cloudflared -e
    Write-Host "cloudflared instalado. Cierra esta ventana, abre otra y vuelve a correr el script."
    exit
}
cloudflared tunnel --url http://localhost:8000
