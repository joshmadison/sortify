# Contributing

Thanks for helping with Sortify! It is a beta, so the most useful
contributions right now are **reports from real setups**: which AI model,
which Paperless-ngx version, what worked and what broke.

- **Bugs and ideas:** open an issue. Never attach real documents, scans,
  page text, names, amounts or tokens – a synthetic PDF is always preferred
  (see [`examples/make_sample_binder.py`](examples/make_sample_binder.py)).
- **Security problems:** report them privately, see [SECURITY.md](SECURITY.md).
- **Pull requests:** welcome. Setup, tests, project layout and the ground
  rules (approval boundary, interfaces, no real data) are in
  [docs/development.md](docs/development.md).

Before opening a PR, run the backend tests and `ruff`, plus
`npm run build` and `npm run lint` in `frontend/`.
