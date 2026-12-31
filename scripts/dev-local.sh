#!/usr/bin/env bash
# Primera demo local: PostgreSQL (Docker) + Django + Vite.
# Uso: pnpm dev:local  (parar con Ctrl+C; los datos NO se borran)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PIDS=()
cleanup() {
  echo ""
  echo "Deteniendo servicios locales (los datos se conservan)..."
  for pid in "${PIDS[@]:-}"; do
    [ -n "$pid" ] && kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo "==> PostgreSQL (Docker Compose)"
docker compose up -d db
for _ in $(seq 1 30); do
  if docker exec worlds-pet-db pg_isready -U "${POSTGRES_USER:-worldspet}" -d "${POSTGRES_DB:-worlds_pet}" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

VOICE_ENABLED_VALUE="${VOICE_ENABLED:-}"
if [ -z "$VOICE_ENABLED_VALUE" ] && [ -f "$ROOT/.env" ]; then
  VOICE_ENABLED_VALUE="$(grep -E '^VOICE_ENABLED=' "$ROOT/.env" | tail -n 1 | cut -d= -f2- || true)"
fi
if [ "$VOICE_ENABLED_VALUE" = "true" ]; then
  echo "==> Sidecar de voz (docker compose perfil voice)"
  docker compose --profile voice up -d voice || echo "Aviso: no se pudo arrancar el sidecar de voz; la conversación de texto seguirá funcionando."
  for _ in $(seq 1 30); do
    if curl -fsS "http://127.0.0.1:${VOICE_PORT:-8011}/healthz" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

echo "==> Migraciones y semilla (idempotente)"
uv --directory apps/api run python manage.py migrate --noinput
uv --directory apps/api run python manage.py seed_pet

echo "==> Backend Django en http://127.0.0.1:8001"
uv --directory apps/api run python manage.py runserver 127.0.0.1:8001 &
PIDS+=($!)

echo "==> Frontend Vite en http://localhost:5173"
pnpm --filter @worldspet/web exec vite --host 127.0.0.1 --port 5173 --strictPort &
PIDS+=($!)

echo ""
echo "THE WORLD'S PET está en marcha:"
echo "  App:      http://localhost:5173"
echo "  API:      http://127.0.0.1:8001/health"
echo "Pulsa Ctrl+C para detener (la memoria en PostgreSQL se conserva)."
wait
