# Installation

> [!NOTE]
> Sortify is beta software. Install it on a machine you control and keep it
> local – it has no login.

## Option A — Docker (recommended)

```bash
git clone https://github.com/joshmadison/sortify.git
cd sortify
docker compose up -d
# open http://localhost:8080
```

Requires Docker with **Compose v2.24 or newer**. The first `up` builds the
image locally, which takes a few minutes.

The image bundles the frontend, the backend and Tesseract OCR with German and
English language data. The compose file:

- binds the app to `127.0.0.1:8080` only,
- stores everything (database, uploads, page images, exports, encrypted
  settings) in the named volume `sortify-data`,
- runs as a non-root user with `no-new-privileges`,
- adds `host.docker.internal` so the container can reach Ollama or
  Paperless-ngx running on the same machine.

To change limits or OCR languages, copy `.env.example` to `.env` and edit it.
See [Configuration](configuration.md).

## Option B — local Python and Node

Requirements:

- Python **3.11 or newer**
- Node.js **20.19+ or 22.12+** and npm
- [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) 5
  with the languages you need (`deu` and `eng` by default), on the `PATH`.
  Without Tesseract the app still runs, but pure image scans yield no text.

### Backend

```bash
cd backend
python -m venv .venv

.venv/Scripts/pip install -r requirements.txt     # Windows
.venv/bin/pip install -r requirements.txt         # Linux / macOS

.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000   # Windows
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000       # Linux / macOS
```

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1
# open http://127.0.0.1:5173
```

The dev server proxies `/api` to the backend on port 8000.

Shortcut scripts do the same: `scripts/run-backend.ps1` and
`scripts/run-frontend.ps1` on Windows, `scripts/run-backend.sh` and
`scripts/run-frontend.sh` on Linux and macOS.

### Single-port setup without Docker

Build the frontend once and the backend serves it itself:

```bash
cd frontend && npm install && npm run build
cd ../backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8000
```

## Where the data lives

| Setup | Location |
|---|---|
| Docker | volume `sortify-data` (mounted at `/data`) |
| Local | `data/` in the repository root, or `SORTIFY_DATA_DIR` |

This folder contains your real documents and the encrypted API key and
Paperless token. Do not commit, share or sync it to a cloud folder by accident.

## Updating

```bash
git pull --ff-only
docker compose up -d --build
```

Local setup: `git pull`, then reinstall the requirements and rebuild the
frontend. Sortify is in beta: until a first release, an update may need a
fresh data folder – check the commit messages.

## Uninstalling and resetting

```bash
docker compose down        # stop, keep data
docker compose down -v     # stop and delete all data, including settings
```

Local setup: stop the backend and delete the data folder.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
