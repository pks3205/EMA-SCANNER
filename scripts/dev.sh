#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 scripts/make_icons.py || true
export PYTHONPATH="$ROOT/backend"
export DATA_PROVIDER="${DATA_PROVIDER:-mock}"
python3 -m uvicorn app.main:app --app-dir "$ROOT/backend" --host 0.0.0.0 --port 8000 &
API_PID=$!
cd "$ROOT/frontend"
npm run dev &
UI_PID=$!
trap 'kill $API_PID $UI_PID 2>/dev/null || true' INT TERM
wait
