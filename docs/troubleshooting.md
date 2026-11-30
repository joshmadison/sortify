# Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| Frontend shows `ECONNREFUSED 127.0.0.1:8000` | Backend not running (dev setup) | Start the backend, reload the page |
| Job warning "Page N: no text could be extracted (OCR failed)" | Tesseract missing, not on `PATH`, or language data missing | Install Tesseract with `deu`/`eng`, reopen the terminal; Docker already includes it |
| OCR text is empty or garbage | Poor scan or wrong language | Rescan at 300 dpi; set `SORTIFY_OCR_LANG` |
| `ModuleNotFoundError` | Requirements not installed in the venv | `pip install -r backend/requirements.txt` |
| Upload fails with `413` | PDF larger than the limit | Raise `SORTIFY_MAX_UPLOAD_MB` |
| Every page became its own document | No AI configured, or the AI block failed | Check the job warning and *Settings → Test connection* |
| AI test: "model was not found" | Model name differs from the server's list | Use one of the names the test lists |
| "The model did not return JSON" | Model ignores the format | Try a larger or instruction-tuned model; keep the default prompt |
| Ollama from Docker: connection refused | `localhost` points to the container | Use `http://host.docker.internal:11434`; on Linux let Ollama listen on `0.0.0.0` |
| A document is split at page 50/51 | AI block boundary | Fix the page ranges in review |
| Job stays in *processing* | Server restarted during processing | Delete the upload and upload again |
| "Sending was interrupted. Check Paperless before sending again." | Server restarted or stopped during a send | Check in Paperless which documents arrived; reject those in Sortify, then send again |
| Push: task timed out | Paperless took longer than 120 s to consume the file | Check Paperless; the document may have arrived anyway – sending again can create a duplicate |
| Paperless test `401` | Wrong or missing token | Create a new token in Paperless |
| "missing permissions: …" or "Paperless refused … (HTTP 403)" | The Paperless user of the token lacks a permission | Grant the named permission under Settings → Users & Groups in Paperless – see [Paperless-ngx](paperless.md#permissions-the-tokens-user-needs) |
| "Uploaded to Paperless (task …), but the result could not be checked" | Upload worked, the status check failed | Check Paperless – the document is probably there; reject it in Sortify instead of sending it again |
| Push: "Missing metadata" | Correspondent, type, tag or storage path does not exist | Create it in Paperless or enable *Create missing metadata* |
| Push: "Custom field … does not exist" | Field not created in Paperless | Create it with the exact name – see [Paperless-ngx](paperless.md) |
| Push: "Custom field … skipped" | Value does not fit the field type or select options | Fix the value in review or adjust the field |
| Push: "Duplicate of Paperless document …" | The PDF is already in Paperless | Nothing to do, or delete it there first |
| `Invalid host header` | You open Sortify under a name other than `localhost` / `127.0.0.1` | Add the name to `SORTIFY_ALLOWED_HOSTS` – only if that access is protected |
| `Cross-site request blocked.` | The request came from another origin (e.g. a separately hosted frontend) | Add that origin to `SORTIFY_CORS_ORIGINS` |
| "Key stored" / "Token stored" disappeared | You changed the scheme, host or port of the URL | Enter the key or token again – this is intentional |
| Upload refused: "the limit is 1000" | PDF has more pages than `SORTIFY_MAX_PAGES` | Split the scan or raise the limit |
| Port already in use | Another instance is running | Stop it or change the port in `docker-compose.yml` |

## Logs

- Docker: `docker compose logs -f sortify`
- Local: the Uvicorn terminal; frontend errors in the browser console.
- Job and document errors are also shown in the UI.

Before posting logs in an issue, remove names, amounts, paths and tokens.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
