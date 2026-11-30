#!/usr/bin/env bash
# Starts the Sortify frontend dev server on http://127.0.0.1:5173 (Linux / macOS).
set -euo pipefail
cd "$(dirname "$0")/../frontend"

[ -d node_modules ] || npm install

exec npm run dev -- --host 127.0.0.1
