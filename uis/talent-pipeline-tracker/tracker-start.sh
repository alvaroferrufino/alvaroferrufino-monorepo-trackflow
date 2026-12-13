#!/bin/sh
set -eu

export TRACKFLOW_API_ORIGIN="${TRACKFLOW_API_ORIGIN:-http://api:8000}"
cd /app/talent-pipeline-tracker
export NODE_ENV=production
npm run build
npm run start -- --hostname 127.0.0.1 --port 3003 &
tracker_pid=$!
node /app/proxy-server.js &
proxy_pid=$!
trap 'kill "$tracker_pid" "$proxy_pid" 2>/dev/null || true' INT TERM EXIT
wait -n "$tracker_pid" "$proxy_pid"
