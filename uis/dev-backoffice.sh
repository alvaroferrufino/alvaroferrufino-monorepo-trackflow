#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
export TRACKFLOW_UI_ROOT="${TRACKFLOW_UI_ROOT:-$ROOT/uis}"
export TRACKFLOW_API_ORIGIN="${TRACKFLOW_API_ORIGIN:-http://127.0.0.1:8000}"
export TRACKFLOW_TEST_PORT="${TRACKFLOW_TEST_PORT:-3001}"
exec node "$ROOT/uis/proxy-server.js"