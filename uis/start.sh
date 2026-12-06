#!/bin/sh
set -eu

# Main Ticket infra-40 interfaces: website (3000) and backoffice (3001).
# The tracker has its own Compose service and startup script.
export TRACKFLOW_API_ORIGIN="${TRACKFLOW_API_ORIGIN:-http://api:8000}"
export TRACKFLOW_PROXY_MODE=main
exec node /app/proxy-server.js
