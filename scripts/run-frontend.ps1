# Starts the Sortify frontend dev server on http://127.0.0.1:5173 (Windows / PowerShell).
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\frontend")

if (-not (Test-Path "node_modules")) {
    npm install
}

npm run dev -- --host 127.0.0.1
