# Usage

## 1. Upload a binder

Open **Process** and drop one PDF – typically one physical binder scanned in a
single pass. The upload limit is 250 MB by default.

Sortify then works in the background:

1. Renders a preview image of every page.
2. Reads the PDF's text layer; pages with less than 40 characters of text go
   through Tesseract OCR.
3. Sends the page text to the AI (if configured) in blocks of up to 50 pages
   and asks for document boundaries and metadata.
4. Cleans the answer so that **every page belongs to exactly one document** –
   out-of-range pages are clamped, overlaps are cut, gaps become single-page
   documents.

Without an AI endpoint every page becomes its own document. Date and amount
are still guessed from German-format text (`05.02.2026`, `1.234,56 EUR`).

> [!TIP]
> To try Sortify without your own paperwork, upload
> [`examples/sample-binder.pdf`](../examples/sample-binder.pdf): eight
> fictitious pages – a tax notice, a two-page bank statement, a library
> reminder, a two-page invoice with a payment plan and two craftsman's invoices.

## 2. Review

The job page lists every suggested document with its page thumbnails and the
model's confidence. For each document you can edit:

| Group | Fields |
|---|---|
| Document | title, date, correspondent, document type, page range |
| Payment | amount (EUR), due date, payment status |
| Filing | tags, storage path, file reference, receipt number, completeness, sphere, business branch |
| Content | summary, notes |

Then **approve** or **reject** it. *Approve all remaining* approves every
document that is still a suggestion. Filters at the top show all documents,
those still to review, approved and rejected ones. Click a thumbnail for a
full-size page view.

> [!NOTE]
> There is no merge or split button yet. To fix a boundary, edit the page
> ranges of the neighbouring documents and reject the one that is no longer
> needed. Sortify does not prevent overlaps you create by hand – check the
> ranges before you export.

## 3. Export or send

**ZIP** downloads one PDF and one TXT per document:

```text
2026/
  Stadt Musterstadt/
    2026-02-09_Stadt-Musterstadt_Notice_Dog-tax-2026.pdf
    2026-02-09_Stadt-Musterstadt_Notice_Dog-tax-2026.txt
README.txt
```

- File name: `YYYY-MM-DD_Correspondent_Type_Short-title.pdf`.
- Unknown date → `Undated` in the name, `Unknown` as the year folder.
- Unknown correspondent → `Unknown`, unknown type → `Document`, no title →
  `Page-<n>`. Clashes get `-2`, `-3`, …
- The TXT lists the Paperless fields, custom fields, summary and notes – a
  filling aid, not an import format.

> [!WARNING]
> The ZIP currently contains **all** documents of the job, including
> unapproved and rejected ones. Only the Paperless push is limited to
> approved documents.

**Dry run** checks what would be sent to Paperless-ngx and what is missing,
without creating anything. **Send to Paperless** uploads approved documents
that were not sent yet. Details: [Paperless-ngx](paperless.md).

## 4. Clean up

*Delete upload* removes the job, its original PDF, page images and export.
Documents already sent to Paperless are not affected.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
