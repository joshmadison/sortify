# Development

```bash
# backend
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests -v     # tests
.venv/bin/python -m ruff check app tests              # lint

# frontend
cd ../frontend
npm ci
npm run build    # type check + production build
npm run lint     # oxlint
```

On Windows use `.venv\Scripts\python`. The tests create their own temporary
data folder and never touch `data/`. CI runs the backend on Python 3.11 and
3.13, builds and lints the frontend, and builds and smoke-tests the Docker
image.

## Project layout

| Path | Purpose |
|---|---|
| `backend/app/` | FastAPI app – see [Architecture](architecture.md) |
| `backend/tests/test_core.py` | Metadata heuristics, file names, PDF split, ZIP export |
| `backend/tests/test_interfaces.py` | Paperless and AI clients against fake servers (`httpx.MockTransport`) |
| `backend/tests/test_push.py` | Approval boundary: only approved documents are sent, dry runs change nothing, no double sends |
| `backend/tests/test_security.py` | Host check, cross-site requests, secrets vs. changed URLs, upload limits, file names |
| `backend/tests/test_spa.py` | Frontend serving and SPA fallback |
| `frontend/src/` | React app |
| `examples/` | Fictitious sample binder and the script that generates it |
| `scripts/` | Start scripts for local development |
| `docs/` | This documentation |

## Ground rules

- **Approval is a hard boundary.** Nothing may reach Paperless-ngx without
  `review_status = 'approved'`, checked again right before each upload.
  Changes near `routers/jobs.py` and `services/paperless_push.py` must keep
  `tests/test_push.py` green.
- **The original upload is never modified.** Export and push cut copies.
- **Interfaces follow the providers.** When changing `services/paperless.py`
  or `services/ai.py`, check against the Paperless-ngx source or the
  provider's API reference and extend `tests/test_interfaces.py`.
- **Prompt and parser stay in sync.** The JSON format in `app/prompts.py`
  must match `_normalize` in `services/ai.py`.
- **English everywhere** in code, UI, API messages and docs. Paperless values
  a user types (tags, correspondents) can be in any language.
- **No real data in the repository** – not in tests, fixtures, screenshots or
  issues. Use `examples/make_sample_binder.py` style synthetic files.

## Contributing

Issues and pull requests are welcome. Sortify is in beta, so reports from
real setups are especially useful: which AI model, which Paperless version,
what worked, what broke.

Before opening a PR:

- run the backend tests and ruff, and `npm run build` plus `npm run lint`,
- keep the approval boundary covered by tests,
- update the docs if behaviour or settings change,
- never attach real documents or tokens.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
