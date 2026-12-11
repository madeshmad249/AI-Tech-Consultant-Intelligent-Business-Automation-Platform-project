#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -d "$ROOT/.venv" ]; then
  python3 -m venv "$ROOT/.venv"
  "$ROOT/.venv/bin/pip" install -r "$ROOT/task1-knowledge-brain/requirements.txt" -r "$ROOT/task3-meeting-to-scope/requirements.txt"
fi

if [ ! -d "$ROOT/task2-inbox-agent/node_modules" ]; then
  (cd "$ROOT/task2-inbox-agent" && npm install)
fi

export TASK1_URL="http://127.0.0.1:8001"
export TASK3_URL="http://127.0.0.1:8003"

(cd "$ROOT/task1-knowledge-brain" && PYTHONPATH="$ROOT:$ROOT/task1-knowledge-brain" "$ROOT/.venv/bin/uvicorn" main:app --host 127.0.0.1 --port 8001) &
(cd "$ROOT/task3-meeting-to-scope" && PYTHONPATH="$ROOT:$ROOT/task3-meeting-to-scope" "$ROOT/.venv/bin/uvicorn" main:app --host 127.0.0.1 --port 8003) &
(cd "$ROOT/task2-inbox-agent" && npm run dev)
