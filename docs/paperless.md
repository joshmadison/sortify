# Paperless-ngx

Sortify works on its own: the ZIP export gives you the split, named PDFs
without any other software. If you run
[Paperless-ngx](https://docs.paperless-ngx.com/), you can optionally connect it
and send approved documents straight to it, with their metadata.

> [!WARNING]
> The Paperless client follows the Paperless-ngx source (API versions 9 and
> 10) and is covered by tests against a fake server, but it has **not yet been
> tested against a real instance**. Start with a test instance or a test tag,
> always run the **dry run** first, and check the first documents in
> Paperless.

## 1. Create an API token

In Paperless-ngx, open your profile and create an auth token. In Sortify go
to **Settings → Paperless-ngx**, enter the URL and the token, save, and click
*Test connection*.

From Docker, a Paperless instance on the same host is reachable via
`http://host.docker.internal:<port>`.

### Permissions the token's user needs

The token acts as the Paperless user who created it. A superuser can do
everything; any other user (or one of their groups) needs these permissions,
set in Paperless under **Settings → Users & Groups**:

| Paperless permission | Why |
|---|---|
| Document: Add | upload documents |
| PaperlessTask: View | check whether an upload was consumed |
| Correspondent, DocumentType, Tag, StoragePath: View | find existing metadata |
| CustomField: View | fill custom fields |
| Correspondent, DocumentType, Tag, StoragePath: Add | only with *Create missing metadata* |

*Test connection*, the dry run and *Send* check these permissions first (via
`/api/ui_settings/`) and name any that are missing – nothing is uploaded until
they are granted.

## 2. Create the custom fields (optional)

Sortify fills these custom fields **if they exist** in Paperless with exactly
these names. It never creates custom fields itself, because data types and
select options cannot be guessed reliably.

| Name | Suggested data type |
|---|---|
| `File reference` | String |
| `Receipt number` | String |
| `Amount` | Monetary |
| `Due date` | Date |
| `Payment status` | Select or String |
| `Sphere` | Select or String |
| `Business branch` | Select or String |
| `Completeness` | Select or String |
| `Document ID` | String |
| `Review status` | Select or String |

Values are converted to the field's type: monetary becomes `EUR1234.50`,
dates `YYYY-MM-DD`, select fields are matched by option label, strings are cut
at 128 characters. Values that do not fit are skipped and reported as a
warning. The connection test shows how many of the fields were found.

## 3. Correspondents, types, tags and storage paths

Sortify looks them up by name (case-insensitive). If one is missing:

- with **Create missing metadata** off, the dry run lists it and the push
  marks that document as failed instead of sending it – create the object in
  Paperless or fix the value in review, then send again;
- with it **on**, Sortify creates it. New objects use matching algorithm
  *None*, so they never auto-assign themselves to other documents. New storage
  paths get the template
  `<name>/{{ created_year }}/{{ correspondent }}/{{ title }}`.

Tags are plain names; a `/` (e.g. `Status/Open`) is part of the name, not a
hierarchy.

## 4. Dry run, then send

1. Approve the documents you want to send.
2. Click **Dry run**. It resolves all metadata and lists what is missing or
   would be created – without writing anything to Paperless.
3. Click **Send to Paperless**. Sortify uploads each approved document that
   was not sent yet, waits for the Paperless task and stores the resulting
   document id.

Rules:

- Only documents with status **approved** are sent. Approval is checked again
  right before each upload, so a document you reject while a send is running
  is skipped.
- Documents already sent are skipped, so you can approve more and send again.
- Only one send per upload runs at a time; a second click is refused. While a
  document is being sent, it cannot be edited.
- A Paperless duplicate check failure is reported per document.
- The dry run cannot guarantee that creating metadata will succeed later.

---

[← Back to README](../README.md) · [Installation](installation.md) · [Usage](usage.md) · [Configuration](configuration.md) · [AI providers](ai-providers.md) · [Paperless-ngx](paperless.md) · [Privacy](privacy-and-security.md) · [Limitations](limitations.md) · [Troubleshooting](troubleshooting.md) · [Architecture](architecture.md) · [Development](development.md)
