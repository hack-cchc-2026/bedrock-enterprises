#!/bin/bash
# Abre una URL pública https://....trycloudflare.com que apunta a tu localhost:8000
command -v cloudflared >/dev/null || brew install cloudflared
cloudflared tunnel --url http://localhost:8000
