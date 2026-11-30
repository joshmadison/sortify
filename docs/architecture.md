# Architecture

```text
Browser (React 19 + Vite)
        │  HTTP/JSON, PDF upload, ZIP download
        ▼
FastAPI backend
  ├─ Routers: jobs, documents, settings
  ├─ Services: processor, pdf_tools, ai, exporter, paperless, paperless_push
  ├─ SQLite: data/app.db
  └─ Files:  data/jobs/<job-id>/
        │
        ├─ OpenAI-compatible endpoint or Ollama
        └─ Paperless-ngx REST API
```

In production (Docker or a built frontend) FastAPI serves the React app and
the API on one port; unknown paths fall back to `index.html` so browser routes
like `/jobs/<id>` survive a reload. In development Vite runs on port 5173 and
proxies `/api` to the backend on port 8000.

## Components

```mermaid
flowchart LR
  subgraph FE[Frontend: React 19 + Vite]
    PP[ProcessPage]
    JP[JobPage + DocumentCard]
    SP[SettingsPage]
    IP[InfoPage]
    API[api.ts]
    PP & JP & SP & IP --> API
  end
  subgraph BE[Backend: FastAPI]
    RJ[routers/jobs]
    RD[routers/documents]
    RS[routers/settings]
    PR[services/processor]
    PT[services/pdf_tools<br/>PyMuPDF + Tesseract]
    AI[services/ai]
    EX[services/exporter + metadata]
    PU[services/paperless_push]
    PC[services/paperless]
    SS[settings_service + secrets]
  end
  subgraph DATA[Local: data/]
    DB[(SQLite)]
    FS[(Original PDF,<br/>page images)]
  end
  API -- HTTP /api --> RJ & RD & RS
  RJ --> PR --> PT
  PR --> AI
  RJ --> EX
  RJ --> PU --> PC
  RS --> SS
  PR & RD & PU --> DB
  PT & EX --> FS
  AI -- page text --> LLM[(OpenAI-compatible / Ollama)]
  PC -- REST v10/v9 --> PL[(Paperless-ngx)]
```

## Upload to review

```mermaid
sequenceDiagram
  actor U as User
  participant F as Frontend
  participant J as routers/jobs
  participant P as processor (background)
  participant T as pdf_tools
  participant A as ai
  participant D as SQLite
  U->>F: Drop PDF
  F->>J: POST /api/jobs
  J->>D: Create job (queued)
  J-->>F: Job id
  J->>P: process_job()
  P->>T: Read pages, OCR, render images
  P->>A: propose_documents(page text)
  A-->>P: Boundaries + metadata
  P->>D: Documents (proposed), job → review
  loop every 2 s while busy
    F->>J: GET /api/jobs/{id}
  end
  U->>F: Check, fix, approve
  F->>J: PATCH /api/documents/{id}
```

## Job status

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> processing
  processing --> review
  processing --> failed
  review --> pushing: Send to Paperless
  pushing --> pushed
  pushing --> push_failed
  push_failed --> pushing: retry
  pushed --> pushing: more approvals
```

## Paperless push

```mermaid
sequenceDiagram
  participant J as routers/jobs
  participant S as paperless_push
  participant C as PaperlessClient
  participant N as Paperless-ngx
  J->>S: push(job, dry_run)
  S->>C: resolve(correspondent, type, tags, storage path, fields)
  C->>N: GET lists (Accept version=10, on 406 version=9)
  alt missing and create_missing
    C->>N: POST create (matching: none)
  end
  loop each approved, not yet pushed document
    S->>C: post_document(PDF, metadata, custom_fields)
    C->>N: POST /api/documents/post_document/
    N-->>C: Task UUID
    C->>N: GET /api/tasks/?task_id=…
    N-->>C: SUCCESS + document id
    S->>S: push_status = pushed
  end
```

## Backend modules

| File | Responsibility |
|---|---|
| `app/main.py` | FastAPI app, CORS, routers, health endpoint, frontend with SPA fallback |
| `app/config.py` | Paths, limits and `SORTIFY_*` environment variables |
| `app/database.py` | SQLite connection, schema and small migrations |
| `app/schemas.py` | Pydantic models for the API |
| `app/records.py` | DB rows → API models |
| `app/prompts.py` | Default AI instructions, fixed output format |
| `app/settings_service.py` | Load/save settings, encrypt/decrypt secrets |
| `app/secrets.py` | Fernet encryption for API key and token |
| `app/routers/jobs.py` | Upload, list, detail, page image, export, approve-all, push |
| `app/routers/documents.py` | Edit and delete documents |
| `app/routers/settings.py` | Read/save settings, connection tests |
| `app/services/processor.py` | Background job: pages → AI → documents |
| `app/services/pdf_tools.py` | Page count, text extraction, OCR, page images, PDF split |
| `app/services/ai.py` | Provider calls, JSON parsing, normalisation, fallback |
| `app/services/metadata.py` | Heuristics, file names, TXT output |
| `app/services/exporter.py` | ZIP export |
| `app/services/paperless.py` | Paperless client: version negotiation, lookups, custom field conversion, upload, task polling |
| `app/services/paperless_push.py` | Approval-gated dry run and push |

## Frontend modules

| File | Responsibility |
|---|---|
| `src/main.tsx` | Entry point: router, fonts, styles |
| `src/App.tsx` | Routing, top bar (Process · Settings · Info), footer |
| `src/api.ts`, `src/types.ts` | Fetch wrapper and API types |
| `src/labels.ts` | Status labels and formatting helpers |
| `src/index.css` | "Index Tab" design system: tokens, components, accessibility media queries |
| `src/pages/ProcessPage.tsx` | Drop zone, recent uploads |
| `src/pages/JobPage.tsx` | Review list with filters, summary and export panel |
| `src/pages/SettingsPage.tsx` | AI endpoint, AI instructions, Paperless |
| `src/pages/InfoPage.tsx` | In-app explanation: workflow, data handling, Paperless setup |
| `src/components/DocumentCard.tsx` | Editable metadata, page strip, approval |
| `src/components/PageViewer.tsx` | Full-size page viewer |
| `src/components/TabNav.tsx` | Segmented top navigation |
| `src/components/Badge.tsx` | Status badges |
| `src/components/Icons.tsx` | Icons and the logo (`LogoMark`) |

## Data model

SQLite with two tables, created on startup.

**`jobs`** – `id`, `filename`, `stored_path`, `status`
(`queued` · `processing` · `review` · `failed` · `pushing` · `pushed` ·
`push_failed`), `stage`, `progress`, `page_count`, `warning`, `error`,
timestamps.

**`documents`** – `job_id`, `page_start`, `page_end`, the Paperless fields
(`title`, `correspondent`, `document_type`, `document_date`, `tags`,
`storage_path`), the custom-field values (`amount`, `due_date`, `reference`,
`receipt_number`, `payment_status`, `sphere`, `branch`, `completeness`),
`summary`, `notes`, `confidence`, `review_status`
(`proposed` · `approved` · `rejected`), `push_status`
(`not_pushed` · `pushing` · `pushed` · `failed`), Paperless task and document
id, `error`, timestamps.

No database constraint prevents overlapping page ranges.

## File storage

```text
data/
  app.db                  SQLite
  settings.json           settings + encrypted secrets
  .secret.key             local encryption key
  jobs/<job-id>/
    original.pdf          the upload, never modified
    pages/page-0001.png   preview images (90 dpi)
    export.zip            last export
```

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/jobs` | Upload a PDF |
| `GET` | `/api/jobs` | List jobs |
| `GET` | `/api/jobs/{id}` | Job with documents |
| `DELETE` | `/api/jobs/{id}` | Delete job and files |
| `GET` | `/api/jobs/{id}/pages/{page}` | Page preview image |
| `GET` | `/api/jobs/{id}/export` | ZIP export |
| `POST` | `/api/jobs/{id}/approve-all` | Approve all proposed documents |
| `POST` | `/api/jobs/{id}/push` | `{"dry_run": true\|false}` |
| `PATCH` | `/api/documents/{id}` | Edit a document |
| `DELETE` | `/api/documents/{id}` | Delete a document |
| `GET` | `/api/settings` | Settings without secrets |
| `PUT` | `/api/settings/ai` | Save AI settings (`system_prompt`: `null` keeps, `""` resets) |
| `PUT` | `/api/settings/paperless` | Save Paperless settings |
| `POST` | `/api/settings/test/ai` | Test the AI connection |
| `POST` | `/api/settings/test/paperless` | Test the Paperless connection |

Interactive docs: `/docs` (Swagger UI).

## Integration notes

- **Paperless API version:** `Accept: application/json; version=10`, on `406`
  version 9, then no version header.
- **Upload:** multipart `post_document` with repeated tag fields and custom
  fields as a JSON object `{field_id: value}`. The client builds the multipart
  body from individual parts on purpose – `httpx` cannot mix list fields and
  files otherwise. Do not "simplify" this without a test.
- **Tasks:** polled every 2 s for up to 120 s; v10 (paginated, lowercase
  status, `related_document_ids`) and v9 (list, uppercase status,
  `related_document`) are both handled.
- **AI parsing:** Markdown fences are stripped, otherwise the first JSON object
  is extracted; a failed block falls back to one page per document.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
