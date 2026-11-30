import { useEffect, useState, type InputHTMLAttributes } from 'react'
import { api } from '../api'
import { PUSH_STATUS, REVIEW_STATUS, stepNo } from '../labels'
import type { DocumentItem } from '../types'
import Badge from './Badge'
import { CheckIcon, ExpandIcon, XIcon } from './Icons'
import PageViewer from './PageViewer'

interface Props {
  jobId: string
  index: number
  document: DocumentItem
  onSaved: (document: DocumentItem) => void
}

interface FormState {
  page_start: string
  page_end: string
  title: string
  correspondent: string
  document_type: string
  document_date: string
  amount: string
  due_date: string
  payment_status: string
  tags: string
  storage_path: string
  reference: string
  receipt_number: string
  sphere: string
  branch: string
  completeness: string
  summary: string
  notes: string
}

type FieldKey = keyof FormState

const MAX_STRIP_PAGES = 8

function toForm(document: DocumentItem): FormState {
  return {
    page_start: String(document.page_start),
    page_end: String(document.page_end),
    title: document.title,
    correspondent: document.correspondent,
    document_type: document.document_type,
    document_date: document.document_date,
    amount: document.amount,
    due_date: document.due_date,
    payment_status: document.payment_status,
    tags: document.tags.join(', '),
    storage_path: document.storage_path,
    reference: document.reference,
    receipt_number: document.receipt_number,
    sphere: document.sphere,
    branch: document.branch,
    completeness: document.completeness,
    summary: document.summary,
    notes: document.notes,
  }
}

function sameForm(a: FormState, b: FormState): boolean {
  return (Object.keys(a) as FieldKey[]).every((key) => a[key] === b[key])
}

function confidenceTone(value: number): string {
  if (value >= 0.75) return 'ok'
  if (value >= 0.4) return 'warn'
  return 'err'
}

function DocumentCard({ jobId, index, document, onSaved }: Props) {
  const [form, setForm] = useState<FormState>(() => toForm(document))
  const [baseline, setBaseline] = useState<FormState>(() => toForm(document))
  const [syncedAt, setSyncedAt] = useState(document.updated_at)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [savedFlash, setSavedFlash] = useState(false)
  const [viewerIndex, setViewerIndex] = useState<number | null>(null)

  const dirty = !sameForm(form, baseline)

  // Pick up server-side changes (e.g. "approve all", push status) as long as
  // the user has no unsaved edits in this card.
  if (document.updated_at !== syncedAt) {
    setSyncedAt(document.updated_at)
    const fresh = toForm(document)
    setBaseline(fresh)
    if (!dirty) setForm(fresh)
  }

  useEffect(() => {
    if (!savedFlash) return
    const timer = window.setTimeout(() => setSavedFlash(false), 1800)
    return () => window.clearTimeout(timer)
  }, [savedFlash])

  function setField(key: FieldKey, value: string) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  // A document that is being sent to Paperless cannot be changed.
  const locked = busy || document.push_status === 'pushing'

  async function save(reviewStatus?: 'approved' | 'rejected' | 'proposed') {
    setBusy(true)
    setError('')
    try {
      const updated = await api.updateDocument(document.id, {
        ...form,
        page_start: Number(form.page_start),
        page_end: Number(form.page_end),
        tags: form.tags
          .split(',')
          .map((tag) => tag.trim())
          .filter(Boolean),
        ...(reviewStatus ? { review_status: reviewStatus } : {}),
      })
      const fresh = toForm(updated)
      setForm(fresh)
      setBaseline(fresh)
      setSyncedAt(updated.updated_at)
      setSavedFlash(true)
      onSaved(updated)
    } catch (exc) {
      setError((exc as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const pages: number[] = []
  for (let page = document.page_start; page <= document.page_end; page += 1) {
    pages.push(page)
  }
  const stripPages = pages.slice(0, MAX_STRIP_PAGES)
  const hiddenPages = pages.length - stripPages.length
  const confidence = Math.round(document.confidence * 100)
  const pageLabel =
    document.page_start === document.page_end
      ? `p. ${document.page_start}`
      : `pp. ${document.page_start}–${document.page_end}`
  const review = REVIEW_STATUS[document.review_status]
  const push = PUSH_STATUS[document.push_status]

  function input(
    key: FieldKey,
    label: string,
    props: InputHTMLAttributes<HTMLInputElement> = {},
  ) {
    return (
      <label className="field">
        <span className="label">{label}</span>
        <input
          value={form[key]}
          onChange={(event) => setField(key, event.target.value)}
          {...props}
        />
      </label>
    )
  }

  return (
    <article className={`card doc-card is-${document.review_status}`}>
      <header className="doc-head">
        <h2>
          <span className="step-no">{stepNo(index)}</span>
          <span className="doc-title">{form.title || 'Untitled document'}</span>
        </h2>
        <div className="doc-badges">
          <Badge tone={review.tone}>{review.label}</Badge>
          {document.push_status !== 'not_pushed' ? (
            <Badge tone={push.tone}>{push.label}</Badge>
          ) : null}
          <span className="doc-id mono">#{document.id.slice(0, 8)}</span>
        </div>
      </header>

      <div className="doc-body">
        <div className="doc-preview">
          <button
            className="preview-main"
            onClick={() => setViewerIndex(0)}
            aria-label={`Enlarge ${pageLabel}`}
          >
            <img src={api.pageUrl(jobId, document.page_start)} alt="" loading="lazy" />
            <span className="preview-expand">
              <ExpandIcon />
            </span>
          </button>
          {pages.length > 1 ? (
            <div className="page-strip">
              {stripPages.map((page, stripIndex) => (
                <button
                  key={page}
                  className="page-thumb"
                  onClick={() => setViewerIndex(stripIndex)}
                  aria-label={`Show page ${page}`}
                >
                  <img src={api.pageUrl(jobId, page)} alt="" loading="lazy" />
                  <span className="mono">{page}</span>
                </button>
              ))}
              {hiddenPages > 0 ? (
                <button
                  className="page-thumb more mono"
                  onClick={() => setViewerIndex(MAX_STRIP_PAGES)}
                  aria-label={`${hiddenPages} more pages`}
                >
                  +{hiddenPages}
                </button>
              ) : null}
            </div>
          ) : null}
          <div className="metrics two-up">
            <div className="metric">
              <div className="v">{pages.length}</div>
              <div className="k">{pages.length === 1 ? 'page' : 'pages'}</div>
            </div>
            <div
              className={`metric conf-${confidenceTone(document.confidence)}`}
              title="How confident the suggestion is"
            >
              <div className="v">
                {confidence}
                <small>%</small>
              </div>
              <div className="k">confidence</div>
            </div>
          </div>
        </div>

        <div className="doc-fields">
          <fieldset className="group">
            <legend>Document</legend>
            <div className="form-grid">
              <label className="field span-2">
                <span className="label">Title</span>
                <input
                  value={form.title}
                  onChange={(event) => setField('title', event.target.value)}
                />
              </label>
              {input('document_date', 'Date', { type: 'date', className: 'mono' })}
              {input('correspondent', 'Correspondent')}
              {input('document_type', 'Document type')}
              <div className="field">
                <span className="label">Pages</span>
                <div className="range-inputs">
                  <input
                    type="number"
                    min={1}
                    className="mono"
                    aria-label="First page"
                    value={form.page_start}
                    onChange={(event) => setField('page_start', event.target.value)}
                  />
                  <span className="range-sep">–</span>
                  <input
                    type="number"
                    min={1}
                    className="mono"
                    aria-label="Last page"
                    value={form.page_end}
                    onChange={(event) => setField('page_end', event.target.value)}
                  />
                </div>
              </div>
            </div>
          </fieldset>

          <fieldset className="group">
            <legend>Payment</legend>
            <div className="form-grid">
              <label className="field">
                <span className="label">Amount</span>
                <span className="input-unit">
                  <input
                    className="mono"
                    inputMode="decimal"
                    placeholder="0.00"
                    value={form.amount}
                    onChange={(event) => setField('amount', event.target.value)}
                  />
                  <span>EUR</span>
                </span>
              </label>
              {input('due_date', 'Due date', { type: 'date', className: 'mono' })}
              {input('payment_status', 'Payment status')}
            </div>
          </fieldset>

          <fieldset className="group">
            <legend>Filing</legend>
            <div className="form-grid">
              <label className="field span-2">
                <span className="label">Tags</span>
                <input
                  value={form.tags}
                  placeholder="Comma-separated"
                  onChange={(event) => setField('tags', event.target.value)}
                />
              </label>
              {input('storage_path', 'Storage path')}
              {input('reference', 'File reference')}
              {input('receipt_number', 'Receipt number')}
              {input('completeness', 'Completeness')}
              {input('sphere', 'Sphere')}
              {input('branch', 'Business branch')}
            </div>
          </fieldset>

          <fieldset className="group">
            <legend>Content</legend>
            <div className="form-grid">
              <label className="field span-3">
                <span className="label">Summary</span>
                <textarea
                  rows={3}
                  value={form.summary}
                  onChange={(event) => setField('summary', event.target.value)}
                />
              </label>
              <label className="field span-3">
                <span className="label">Notes</span>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(event) => setField('notes', event.target.value)}
                />
              </label>
            </div>
          </fieldset>

          {document.error ? (
            <p className="alert err" role="alert">
              {document.error}
            </p>
          ) : null}
          {error ? (
            <p className="alert err" role="alert">
              {error}
            </p>
          ) : null}
        </div>
      </div>

      <footer className="doc-actions">
        <span className="save-state" aria-live="polite">
          {dirty ? (
            <span className="dirty">Unsaved changes</span>
          ) : savedFlash ? (
            <span className="saved">
              <CheckIcon /> Saved
            </span>
          ) : null}
        </span>
        <div className="btn-row">
          <button
            className="btn btn-ghost btn-sm"
            disabled={locked || !dirty}
            onClick={() => void save()}
          >
            Save
          </button>
          {document.review_status === 'rejected' ? (
            <button
              className="btn btn-ghost btn-sm"
              disabled={locked}
              onClick={() => void save('proposed')}
            >
              Undo reject
            </button>
          ) : (
            <button
              className="btn btn-ghost btn-sm btn-danger"
              disabled={locked}
              onClick={() => void save('rejected')}
            >
              <XIcon /> Reject
            </button>
          )}
          {document.review_status === 'approved' ? (
            <button
              className="btn btn-ok btn-sm"
              disabled={locked || !dirty}
              onClick={() => void save('approved')}
            >
              <CheckIcon /> {dirty ? 'Save & keep approved' : 'Approved'}
            </button>
          ) : (
            <button
              className="btn btn-sm"
              disabled={locked}
              onClick={() => void save('approved')}
            >
              <CheckIcon /> Approve
            </button>
          )}
        </div>
      </footer>

      {viewerIndex !== null ? (
        <PageViewer
          jobId={jobId}
          pages={pages}
          index={Math.min(viewerIndex, pages.length - 1)}
          onIndexChange={setViewerIndex}
          onClose={() => setViewerIndex(null)}
        />
      ) : null}
    </article>
  )
}

export default DocumentCard
