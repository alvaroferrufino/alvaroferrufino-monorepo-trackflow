#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
export TRACKFLOW_UI_ROOT="${TRACKFLOW_UI_ROOT:-$ROOT/uis/backoffice}"
export TRACKFLOW_API_ORIGIN="${TRACKFLOW_API_ORIGIN:-http://127.0.0.1:8000}"
exec node "$ROOT/uis/proxy-server.js"