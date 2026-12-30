#!/usr/bin/env bash
# Base de datos E2E aislada para la prueba manual de dos cuentas (Sprint 5).
#
# Uso:
#   bash scripts/e2e-local.sh prepare   # crea/migra/siembra SOLO worlds_pet_e2e
#   bash scripts/e2e-local.sh start     # prepare + Django/Vite en loopback
#   CONFIRM_E2E_DB=worlds_pet_e2e bash scripts/e2e-local.sh reset
#
# Guardas: el destino debe coincidir con ^worlds_pet_e2e(_[a-z0-9_]+)?$ y
# nunca puede ser la BD de desarrollo (worlds_pet) ni la de tests de pytest
# (worlds_pet_test). No modifica .env ni la BD habitual. AI_PROVIDER=mock y
# correo por consola: coste cero, sin llamadas reales.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

read_env() {
  local key="$1" fallback="${2:-}"
  local value=""
  if [[ -f .env ]]; then
    value="$(grep -E "^${key}=" .env | tail -n 1 | cut -d= -f2- || true)"
  fi
  value="${value%\"}"; value="${value#\"}"; value="${value%\'}"; value="${value#\'}"
  printf '%s' "${value:-$fallback}"
}

PG_USER="$(read_env POSTGRES_USER worldspet)"
PG_PASS="$(read_env POSTGRES_PASSWORD)"
PG_PORT="$(read_env POSTGRES_PORT 5433)"
DEV_DB="$(read_env POSTGRES_DB worlds_pet)"
TARGET="${E2E_DB_NAME:-worlds_pet_e2e}"

if [[ ! "$TARGET" =~ ^worlds_pet_e2e(_[a-z0-9_]+)?$ ]]; then
  echo "ERROR: la BD e2e debe llamarse worlds_pet_e2e[_sufijo]; recibido: $TARGET" >&2
  exit 2
fi
if [[ "$TARGET" == "$DEV_DB" || "$TARGET" == "worlds_pet" || "$TARGET" == "worlds_pet_test" ]]; then
  echo "ERROR: destino prohibido (es la BD de desarrollo o de tests): $TARGET" >&2
  exit 2
fi
if [[ -z "$PG_PASS" ]]; then
  echo "ERROR: falta POSTGRES_PASSWORD (en .env local o en el entorno)." >&2
  exit 2
fi

prepare_db() {
  echo "==> PostgreSQL (Docker Compose, solo loopback)"
  docker compose up -d db >/dev/null
  for _ in $(seq 1 30); do
    if docker exec worlds-pet-db pg_isready -U "$PG_USER" -d postgres >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done

  local exists
  exists="$(docker exec worlds-pet-db psql -U "$PG_USER" -d postgres -tAc \
    "SELECT 1 FROM pg_database WHERE datname = '$TARGET'")"
  if [[ "$exists" != "1" ]]; then
    echo "==> Creando BD aislada: $TARGET"
    docker exec worlds-pet-db createdb -U "$PG_USER" "$TARGET"
  fi

  export DATABASE_URL="postgresql://${PG_USER}:${PG_PASS}@localhost:${PG_PORT}/${TARGET}"
  export AI_PROVIDER=mock
  export EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
  export FRONTEND_BASE_URL=http://127.0.0.1:5173
  export VITE_API_URL=http://127.0.0.1:8001
  export WORLDS_PET_RUNTIME=e2e

  echo "==> Migraciones + semilla idempotente en $TARGET"
  uv --directory apps/api run python manage.py migrate --noinput
  uv --directory apps/api run python manage.py seed_pet
}

case "${1:-prepare}" in
  prepare)
    prepare_db
    echo "BD e2e lista: $TARGET"
    ;;
  reset)
    if [[ "${CONFIRM_E2E_DB:-}" != "$TARGET" ]]; then
      echo "ERROR: para resetear define CONFIRM_E2E_DB=$TARGET exactamente." >&2
      exit 2
    fi
    docker compose up -d db >/dev/null
    echo "==> Eliminando SOLO la BD e2e: $TARGET"
    docker exec worlds-pet-db psql -U "$PG_USER" -d postgres \
      -c "DROP DATABASE IF EXISTS \"$TARGET\" WITH (FORCE)"
    prepare_db
    ;;
  start)
    prepare_db
    PIDS=()
    cleanup() {
      for pid in "${PIDS[@]:-}"; do kill "$pid" 2>/dev/null || true; done
      wait 2>/dev/null || true
    }
    trap cleanup INT TERM EXIT
    uv --directory apps/api run python manage.py runserver 127.0.0.1:8001 &
    PIDS+=($!)
    pnpm --filter @worldspet/web exec vite --host 127.0.0.1 --port 5173 --strictPort &
    PIDS+=($!)
    echo "E2E en marcha: http://127.0.0.1:5173 (Ctrl+C para detener)"
    wait
    ;;
  *)
    echo "Uso: $0 prepare|start|reset" >&2
    exit 2
    ;;
esac
