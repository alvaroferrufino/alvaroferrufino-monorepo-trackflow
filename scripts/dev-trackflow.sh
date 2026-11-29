#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
API_ENV="$ROOT/services/api/.env.local"
FRONTEND_ENV="$ROOT/uis/talent-pipeline-tracker/.env.local"

if [[ ! -f "$API_ENV" ]]; then
  mkdir -p "$(dirname "$API_ENV")"
  SECRET="$(openssl rand -hex 32)"
  cat > "$API_ENV" <<EOF
TRACKFLOW_SECRET_KEY=$SECRET
TRACKFLOW_CORS_ORIGINS=http://localhost:3001
TRACKFLOW_RECORDS_DB=$ROOT/services/api/data/records.json
EOF
  chmod 600 "$API_ENV"
  echo "Created persistent local API configuration: $API_ENV"
fi

set -a
source "$API_ENV"
set +a
export TRACKFLOW_CORS_ORIGINS="${TRACKFLOW_CORS_ORIGINS:+$TRACKFLOW_CORS_ORIGINS,}http://localhost:3001"
if [[ -n "${CODESPACE_NAME:-}" ]]; then
  DOMAIN="${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  export TRACKFLOW_CORS_ORIGINS="$TRACKFLOW_CORS_ORIGINS,https://${CODESPACE_NAME}-3001.${DOMAIN}"
fi

if [[ ! -f "$FRONTEND_ENV" ]]; then
  if [[ -n "${CODESPACE_NAME:-}" ]]; then
    DOMAIN="${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
    printf 'NEXT_PUBLIC_API_URL=https://%s-8000.%s\n' "$CODESPACE_NAME" "$DOMAIN" > "$FRONTEND_ENV"
  else
    printf 'NEXT_PUBLIC_API_URL=http://localhost:8000\n' > "$FRONTEND_ENV"
  fi
fi

"$ROOT/.venv/bin/uvicorn" services.api.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!
cleanup() {
  kill "$API_PID" 2>/dev/null || true
  wait "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd "$ROOT/uis/talent-pipeline-tracker"
npm run dev -- --hostname 0.0.0.0 --port 3001