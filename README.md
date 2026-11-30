<p align="center"><img src="docs/assets/logo.svg" alt="Sortify logo" width="88"></p>

<h1 align="center">Sortify</h1>

<p align="center">
  <b>Paperwork, in order.</b><br>
  <sub>Turns one big scan into the individual documents it contains — self-hosted, for one user on their own machine.</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/status-beta%20%C2%B7%20in%20development-E0702B.svg" alt="Status: beta, in development">
  <a href="https://github.com/joshmadison/sortify/actions/workflows/ci.yml"><img src="https://github.com/joshmadison/sortify/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1F4D43.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white" alt="Docker ready">
</p>

> [!WARNING]
> **Beta – in active development and not yet sufficiently tested.**
> Sortify works end to end on sample files, but it has **not been tested with
> real AI providers or a real Paperless-ngx instance yet** – only against test
> servers that mirror their APIs. Expect rough edges and breaking changes. Try
> it on copies and keep your original scans. See
> [Status and limitations](docs/limitations.md).

Sortify is a self-hosted web app that **splits a scanned PDF into its
individual documents**. Scan a whole binder or a stack of mail in one go,
upload the PDF, and Sortify finds where each letter, invoice or statement
starts and ends. It suggests a title, correspondent, type, date, amount and
tags for each one, and you check every suggestion before anything leaves the
app.

The result is a tidy set of single PDFs, named and sorted by year and
correspondent, ready to download. If you use
[Paperless-ngx](https://docs.paperless-ngx.com/), Sortify can also send the
approved documents straight to it – an optional bridge, not a requirement.

No account, no cloud service of its own. Your scans stay on your machine –
unless you point the AI step at a hosted model.

<p align="center">
  <img src="docs/assets/review.png" alt="Sortify review screen: an 8-page sample binder split into 6 documents, two of them approved, with editable metadata and a summary and export panel" width="100%">
</p>
<p align="center">
  <sub>A fictitious 8-page sample binder, split into 6 documents and ready for review.</sub>
</p>

## Features

- **One upload, many documents.** Drop in a whole binder; Sortify proposes
  the document boundaries and keeps every page in exactly one document.
- **OCR built in.** Uses the PDF's text layer, falls back to Tesseract
  (`deu+eng` by default) for pure image scans.
- **Your choice of AI.** Any OpenAI-compatible endpoint or a local
  [Ollama](https://ollama.com/) model. Without AI, every page becomes its own
  document and you can still review and export.
- **Editable instructions.** Tune document types, tags and storage paths in
  the AI prompt; a custom prompt cannot change the output format.
- **Human in the loop.** Edit metadata and page ranges, approve or reject each
  document before you export or send it anywhere.
- **Clean output.** Download a ZIP with one PDF per document, named
  `YYYY-MM-DD_Correspondent_Type_Title.pdf` and sorted into
  `Year/Correspondent/` folders, each with a TXT of its metadata.
- **Optional Paperless-ngx bridge.** Send approved documents directly to your
  Paperless-ngx instance – with a dry run first, tags, storage paths and typed
  custom fields.

## How it works

<p align="center">
  <img src="docs/assets/workflow.png" alt="Sortify workflow: scan the whole binder, Sortify reads every page (text layer or OCR), your LLM endpoint suggests the split and metadata, you review and approve, then download a ZIP of single PDFs or send them to Paperless-ngx (optional)" width="100%">
</p>

## Quick start

```bash
git clone https://github.com/joshmadison/sortify.git
cd sortify && docker compose up -d
# open http://localhost:8080
```

Needs Docker with Compose v2.24 or newer; the first start builds the image
locally and takes a few minutes. Then open **Settings**, add an AI endpoint (or skip it), and upload a PDF on
**Process**. Want to try it without your own paperwork? Use the fictitious
[`examples/sample-binder.pdf`](examples/sample-binder.pdf).

Local Python + Node setup without Docker: **[Installation](docs/installation.md)**.

> [!IMPORTANT]
> Sortify has **no login**. The Docker setup binds to `127.0.0.1` on purpose.
> Do not expose it to your LAN or the internet without putting authentication
> in front of it. See [Privacy and security](docs/privacy-and-security.md).

## Documentation

| | |
|---|---|
| **[Installation](docs/installation.md)** | Docker, local Python/Node, Tesseract, updating |
| **[Usage](docs/usage.md)** | Upload, review, approve, export format |
| **[Configuration](docs/configuration.md)** | Settings page and environment variables |
| **[AI providers](docs/ai-providers.md)** | OpenAI-compatible endpoints, Ollama, prompt, limits |
| **[Paperless-ngx (optional)](docs/paperless.md)** | Connect an instance: token, custom fields, dry run and send |
| **[Privacy and security](docs/privacy-and-security.md)** | Where your data goes and what to keep local |
| **[Status and limitations](docs/limitations.md)** | What is tested, known issues, roadmap |
| **[Troubleshooting](docs/troubleshooting.md)** | Common messages and what to do |
| **[Architecture](docs/architecture.md)** | Components, data model, API |
| **[Development](docs/development.md)** | Tests, lint, project layout, contributing |

Security policy: [SECURITY.md](SECURITY.md) · Contributing: [CONTRIBUTING.md](CONTRIBUTING.md)

## License

MIT — see [LICENSE](LICENSE). The UI bundles the typefaces
[Fraunces](https://github.com/undercasetype/Fraunces),
[Inter](https://github.com/rsms/inter) and
[IBM Plex Mono](https://github.com/IBM/plex) via
[Fontsource](https://fontsource.org/) (SIL Open Font License 1.1).

Sortify is not affiliated with the Paperless-ngx project. Always keep your
original scans; use at your own risk.
