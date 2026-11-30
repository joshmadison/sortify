# Examples

`sample-binder.pdf` is a **fictitious** 8-page binder for trying Sortify. All
names, addresses, numbers and amounts are invented.

| Pages | Document |
|---|---|
| 1 | Dog tax notice from a city tax office |
| 2–3 | Bank statement no. 7 (two pages) |
| 4 | Library reminder for an overdue book |
| 5–6 | Music school fee invoice with a payment plan (two pages) |
| 7 | Bicycle repair invoice, paid in cash |
| 8 | Painter's invoice |

The pages are German, like the paperwork Sortify was built for, and carry a
text layer, so the sample also works without Tesseract.

Regenerate it with:

```bash
backend/.venv/bin/python examples/make_sample_binder.py
```
