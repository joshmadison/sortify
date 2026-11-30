# Configuration

Most settings live in the app under **Settings** and are stored in the data
folder (`settings.json`). Secrets are encrypted there; see
[Privacy and security](privacy-and-security.md).

## Settings page

![Settings page with an Ollama endpoint and the editable AI instructions](assets/settings.png)

### AI endpoint

| Field | Meaning |
|---|---|
| Provider | *OpenAI-compatible* or *Ollama* |
| Base URL | e.g. `https://api.openai.com/v1` or `http://localhost:11434` |
| Model | model name as listed by the server |
| Temperature | default `0.1`; for OpenAI-compatible servers it is dropped automatically if the model rejects it |
| API key | only if the server needs one; never shown again after saving |

*Test connection* saves the form, then checks the endpoint and that the model
is listed. Details and examples: [AI providers](ai-providers.md).

### AI instructions

The system prompt that tells the model how to split binders and fill in
metadata – document types, storage paths, tag conventions, language. The JSON
output format is appended by the app and shown read-only below the editor, so
a custom prompt cannot break parsing. *Reset to default* puts the built-in
instructions back in the editor; click *Save prompt* to apply them. Changes
apply to the next upload.

### Paperless-ngx (optional)

| Field | Meaning |
|---|---|
| URL | base URL of your instance, e.g. `http://paperless.local:8000`, or `http://host.docker.internal:8000` from Docker |
| API token | from your Paperless profile; never shown again after saving |
| Default tags | added to every document that is sent |
| Create missing metadata | create correspondents, document types, tags and storage paths that do not exist yet |

*Test connection* saves the form, then reports the document count, Paperless
version, the API version in use and how many of the expected custom fields
exist. See [Paperless-ngx](paperless.md).

> [!NOTE]
> Leaving the key or token field empty keeps the stored value – as long as the
> server stays the same. If you change the server of the AI or Paperless URL (scheme, host or port),
> the stored secret is dropped and you have to enter it again, so it can never
> be sent to a different server by accident. There is no button to clear a
> secret yet; delete `settings.json` in the data folder to reset everything.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `SORTIFY_DATA_DIR` | `<repo>/data` (Docker: `/data`) | Database, uploads, exports, settings |
| `SORTIFY_MAX_UPLOAD_MB` | `250` | Maximum PDF size |
| `SORTIFY_MAX_PAGES` | `1000` | Maximum pages per PDF |
| `SORTIFY_OCR_LANG` | `deu+eng` | Tesseract languages, `+`-separated |
| `SORTIFY_AI_MAX_PAGES` | `50` | Pages per AI request |
| `SORTIFY_AI_TIMEOUT` | `180` | AI request timeout in seconds |
| `SORTIFY_PAPERLESS_TIMEOUT` | `180` | Paperless request timeout in seconds |
| `SORTIFY_ALLOWED_HOSTS` | *(empty)* | Extra host names the app answers to, comma-separated. `localhost` and `127.0.0.1` are always allowed |
| `SORTIFY_CORS_ORIGINS` | *(empty)* | Origins allowed to call the API from another site, comma-separated. Only needed if you serve the frontend separately |

With Docker, put them in `.env` (copy `.env.example`). For OCR languages other
than German and English, also add the matching `tesseract-ocr-<lang>` package
in the `Dockerfile`.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
