# Privacy and security

Sortify handles the kind of paperwork people least want to leak: bank
statements, tax notices, invoices, insurance letters. It is built to keep
that data local – but it is **beta software for one local user**, not a
hardened multi-user service.

## Where your data goes

| Data | Stays local | Leaves the machine |
|---|---|---|
| Uploaded PDF, page images, exports | Data folder | Never, unless you send documents to Paperless |
| Page text (OCR) | Data folder | **Sent to the AI endpoint** you configure |
| Approved documents + metadata | Data folder | Sent to **your** Paperless-ngx instance on *Send* |
| AI key, Paperless token | Encrypted in `settings.json` | Only to the respective service |

Sortify itself has no telemetry, no analytics and no external font or CDN
requests. With a local AI (e.g. Ollama) and a local Paperless instance,
nothing leaves your network.

## Keep it local

- **No login.** Anyone who can reach the port can see every upload and use the
  stored Paperless token. Keep the default binding to `127.0.0.1`.
- Do not forward the port or put it behind a reverse proxy without
  authentication (e.g. basic auth, an SSO proxy or a VPN like Tailscale).

Because a website you have open in your browser can also try to talk to
`localhost`, Sortify adds two cheap protections:

- **Host check.** Requests are only answered for `localhost` and `127.0.0.1`
  (plus `SORTIFY_ALLOWED_HOSTS`). This blocks DNS-rebinding attacks,
  where a malicious site makes its own domain point at your machine.
- **Cross-site check.** Requests that change something (upload, edit, approve,
  send, settings) are refused when the browser marks them as coming from
  another site (`Sec-Fetch-Site`, `Origin`). No CORS is enabled by default.

These are not a substitute for authentication – they only protect a
single-user setup on localhost.

## Secrets

- The AI key and the Paperless token are encrypted with
  [Fernet](https://cryptography.io/en/latest/fernet/) and never returned to
  the browser – the UI only sees whether they are set.
- The key lives next to the data in `.secret.key`. This protects against
  accidentally sharing `settings.json`, **not** against someone with access to
  the data folder.
- If you change the server (scheme, host or port) of the AI or Paperless URL
  without entering a new key
  or token, the stored one is dropped – a secret never follows the URL to a
  different server.
- On Linux and macOS the data folder, database, key and uploads are created
  readable by your user only.
- Documents themselves are not encrypted at rest. Use disk encryption.

## The data folder

Local setup: `data/` in the repository root (ignored by Git). Docker: the
`sortify-data` volume.

- Never commit it, attach it to an issue or sync it to a shared cloud folder.
- Deleting an upload in the app removes its files; there are no automatic
  retention periods yet.
- Error messages from external services can contain response bodies. Check
  logs for names, amounts and tokens before sharing them.

## Other known risks

- AI and Paperless URLs are entered by the user and requested by the server
  (SSRF is possible by design; do not let untrusted people change settings).
- Uploads are limited in size (250 MB), page count (1000) and render size, so
  a crafted PDF cannot exhaust memory as easily – but PDF parsing is still
  complex; only process files you trust.
- Scanned text is untrusted input to the AI and can try to steer it (prompt
  injection). Every document still needs human approval before it is sent.

Report vulnerabilities privately – see [SECURITY.md](../SECURITY.md).

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
