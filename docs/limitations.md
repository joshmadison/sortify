# Status and limitations

> [!WARNING]
> **Sortify is a beta in active development and not yet sufficiently
> tested.** Use it on copies, keep your original scans, and check everything
> it sends to Paperless-ngx.

## What is tested

| Area | Status |
|---|---|
| Upload, text extraction, OCR fallback, page images | ✅ unit-tested and tried with sample PDFs |
| AI client (OpenAI-compatible, Ollama) | ✅ tested against fake servers that mirror the APIs · ⚠️ **not yet with real providers** |
| Paperless-ngx client (API v9/v10) | ✅ tested against a fake server built from the Paperless source · ⚠️ **not yet with a real instance** |
| Review UI | ✅ builds and lints · ⚠️ only manually tried |
| ZIP export | ✅ unit-tested |
| Docker image | ⚙️ built and smoke-tested by CI on every push |
| Real-world binders (hundreds of pages, poor scans) | ⚠️ **open** |

## Known limitations

- **Segmentation is a suggestion.** It depends heavily on the model and on
  scan quality. Always review.
- **AI block boundaries.** Pages are sent in blocks of 50; a document that
  crosses a boundary is split.
- **No merge/split UI.** Page ranges can be edited, but there is no dedicated
  merge or split action, and manual overlaps are not prevented.
- **Export contains every document**, not only approved ones.
- **No cancel** for a running job. A server restart during processing leaves
  the job in *processing* (delete it and upload again). A send cut off by a
  restart is marked as interrupted on the next start – check Paperless before
  sending again.
- **Task timeouts.** A document whose Paperless task takes longer than 120 s
  is marked failed even if Paperless consumes it later; sending it again can
  create a duplicate.
- **One user, no login, in-process background tasks.** No queue, no worker,
  no multi-user support.
- **No back-page detection.** Missing pages from simplex scans are not
  flagged automatically.
- **Custom fields are not created** in Paperless; create them yourself.
- **German-first heuristics.** Without AI, dates and amounts are parsed in
  German formats only.

## Roadmap

Roughly in this order:

1. Verify against a real Paperless-ngx instance and real AI providers.
2. Better segmentation: overlapping AI blocks, a second pass at block
   boundaries, measured quality.
3. Merge and split documents in the review UI; prevent overlaps.
4. Export only approved documents (or make it a choice).
5. Cancel button and recovery of stuck jobs.
6. Flag likely missing back pages.
7. Optional authentication for use beyond localhost.

Ideas, bug reports and test results with real setups are very welcome – see
[Development](development.md).

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
