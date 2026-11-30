#!/usr/bin/env bash
# Starts the Sortify backend on http://127.0.0.1:8000 (Linux / macOS).
set -euo pipefail
cd "$(dirname "$0")/../backend"

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

exec .venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
