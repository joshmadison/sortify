# Security policy

Sortify is **beta software** for a single local user. It has no login and is
not meant to be reachable from a network you do not fully control.

## Supported versions

Only the latest commit on the `main` branch is supported. There are no
releases or backports yet.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private
vulnerability reporting:

<https://github.com/joshmadison/sortify/security/advisories/new>

Include:

- the affected endpoint or component
- a minimal reproduction (request, synthetic PDF, configuration)
- the impact you observed
- the commit hash

Do not attach real scans, personal data, API keys or Paperless tokens. A
synthetic reproduction is preferred.

## Scope

Useful reports include path traversal via uploads or stored paths, secrets
leaking to the browser or into logs, PDF parser crashes, bypasses of the
upload size limit, and ways to push documents to Paperless-ngx that were not
approved.

## Known, documented risks

These are deliberate limits of the current beta, not vulnerabilities:

- **No authentication.** Anyone who can reach the port can read every
  uploaded document and use the stored Paperless token. Keep the default
  binding to `127.0.0.1`. A host check (against DNS rebinding) and a
  cross-site request check reduce the risk from websites open in the same
  browser, but they do not replace a login.
- **Local key next to the data.** API keys and the Paperless token are
  encrypted with a key stored in the same data folder. This protects against
  accidentally sharing `settings.json`, not against access to the machine.
- **Documents are not encrypted at rest.**
- **AI and Paperless URLs are user-defined** and requested by the server.
- **Document text is untrusted input to the AI.** A crafted scan can influence
  the suggestions; that is why every document needs human approval.

## Operational expectations

This is a hobby project without a bug bounty. Reports are handled on a
best-effort basis.
