# AI providers

The AI step is optional. Without it, every page becomes its own document and
you split and fill in metadata by hand during review.

> [!CAUTION]
> The AI receives the **text of your pages**. With a hosted provider that text
> leaves your machine. For private or business paperwork, prefer a local model
> (Ollama, LM Studio, llama.cpp …) or check your provider's data-retention
> terms first.

> [!NOTE]
> The provider integrations follow the published APIs and are covered by tests
> against fake servers. They have **not yet been verified against real
> providers** – please report what works and what does not.

## OpenAI-compatible endpoints

Any server that implements `POST /chat/completions` and `GET /models`:
OpenAI, Azure-style gateways, OpenRouter, LM Studio, vLLM, llama.cpp server,
LiteLLM and others.

| Field | Example |
|---|---|
| Provider | OpenAI-compatible |
| Base URL | `https://api.openai.com/v1` · `http://localhost:1234/v1` (LM Studio) |
| Model | the exact id from `GET /models` |
| API key | if the server needs one |

Sortify asks for JSON mode (`response_format: json_object`). If the server
answers `400`/`422`, it retries without `response_format` and then without
`temperature` – reasoning models often reject both.

## Ollama

| Field | Example |
|---|---|
| Provider | Ollama |
| Base URL | `http://localhost:11434` (with or without `/api`) |
| Model | e.g. `llama3.1:8b`, `qwen2.5:14b` |

Sortify uses `/api/chat` with `format: "json"` and sizes `num_ctx` to the
input (Ollama's small default context silently truncates long prompts).

**Docker:** inside the container `localhost` is the container itself. Use
`http://host.docker.internal:11434` to reach Ollama on the host. On Linux,
Ollama must listen on an address the container can reach
(`OLLAMA_HOST=0.0.0.0`, firewall permitting).

## The prompt

**Settings → AI instructions** holds the editable part of the system prompt.
The default asks the model to:

- assign every page to exactly one document, using absolute page numbers,
- start a new document at a new letterhead, date, sender or "page 1 of n",
- never invent data,
- write title, summary and notes in English, keep names as printed,
- use the external party as correspondent,
- pick document types, storage paths, tags and payment states from a
  suggested list.

Adapt these lists to your own Paperless conventions. The JSON output format is
always appended by the app and cannot be edited.

## Limits

- Up to **50 pages** per request (`SORTIFY_AI_MAX_PAGES`) and **1200
  characters** per page.
- Blocks are processed independently. A document that crosses a block boundary
  (e.g. pages 50–51) is split in two – fix it in review.
- If a block fails (timeout, invalid JSON), its pages fall back to one page
  per document and the job shows a warning.
- Scanned text is untrusted input. A page that contains instructions can
  influence the suggestions; that is one more reason every document needs
  approval.
- There is no cancel button for a running job yet.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
