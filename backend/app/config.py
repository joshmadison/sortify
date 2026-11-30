from __future__ import annotations

import os
from pathlib import Path

# backend/app/config.py -> repository root
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("SORTIFY_DATA_DIR", BASE_DIR / "data"))
JOBS_DIR = DATA_DIR / "jobs"
DB_PATH = DATA_DIR / "app.db"
SETTINGS_PATH = DATA_DIR / "settings.json"
SECRET_PATH = DATA_DIR / ".secret.key"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"

MAX_UPLOAD_BYTES = int(os.getenv("SORTIFY_MAX_UPLOAD_MB", "250")) * 1024 * 1024
OCR_LANG = os.getenv("SORTIFY_OCR_LANG", "deu+eng")
AI_MAX_PAGES_PER_REQUEST = int(os.getenv("SORTIFY_AI_MAX_PAGES", "50"))
AI_TIMEOUT_SECONDS = int(os.getenv("SORTIFY_AI_TIMEOUT", "180"))
PAPERLESS_TIMEOUT_SECONDS = int(os.getenv("SORTIFY_PAPERLESS_TIMEOUT", "180"))
MAX_PAGES = int(os.getenv("SORTIFY_MAX_PAGES", "1000"))


def _csv(name: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


# Host names the app answers to. Anything else is rejected, which blocks DNS
# rebinding attacks from websites open in the same browser.
ALLOWED_HOSTS = ["localhost", "127.0.0.1", *_csv("SORTIFY_ALLOWED_HOSTS")]
# Only needed when the frontend is served from a different origin
# (VITE_API_BASE). The Vite dev server proxies /api with the browser's Host
# header (changeOrigin: false), so it needs none.
CORS_ORIGINS = _csv("SORTIFY_CORS_ORIGINS")

# Uploads, page images and secrets are private: create files and folders for
# the owner only (no effect on Windows).
os.umask(0o077)
for directory in (DATA_DIR, JOBS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
