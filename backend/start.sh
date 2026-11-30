#!/bin/bash

set -e

echo "[$(date -Iseconds)] Verificando migrações do banco de dados..."
alembic upgrade head
echo "[$(date -Iseconds)] Migrações aplicadas."

echo "[$(date -Iseconds)] Iniciando Uvicorn (workers=1 — APScheduler em processo)..."
# --no-proxy-headers: o IP do cliente é decidido só por app/auth.py (ip_da_requisicao),
# com IP_CABECALHO_CLIENTE e IP_PROXIES_CONFIAVEIS (A-28). O uvicorn com
# --forwarded-allow-ips "*" usaria o 1º item do X-Forwarded-For, que o cliente forja.
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 1 \
    --no-proxy-headers \
    --log-level info