#!/usr/bin/env bash
# Launch the Mongolia TV channel browser.
set -euo pipefail
cd "$(dirname "$0")"
PORT="${1:-8765}"
echo "Mongolia TV → http://127.0.0.1:${PORT}/"
echo "Press Ctrl+C to stop."
python3 -m http.server "${PORT}" --bind 127.0.0.1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
sleep 1
if command -v xdg-open >/dev/null 2>&1; then xdg-open "http://127.0.0.1:${PORT}/" >/dev/null 2>&1 || true; fi
wait $SERVER
