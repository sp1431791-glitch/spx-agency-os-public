#!/bin/sh
# Render free-tier start: dashboard web server only (no tokens on Render).
mkdir -p /data
export WEB_HOST=0.0.0.0
export WEB_PORT="${PORT:-10000}"
exec python3 /app/web_server.py
