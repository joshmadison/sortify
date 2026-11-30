import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge'
import DocumentCard from '../components/DocumentCard'
import {
  CheckIcon,
  ChevronLeft,
  DownloadIcon,
  SendIcon,
  TrashIcon,
  XIcon,
} from '../components/Icons'
import { BUSY_JOB_STATUSES, jobStatus, plural } from '../labels'
import type { DocumentItem, Job, PushReport, ReviewStatus } from '../types'

type Filter = 'all' | ReviewStatus

const FILTERS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'proposed', label: 'To review' },
  { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' },
]

function JobPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState('')
  const [pushReport, setPushReport] = useState<PushReport | null>(null)
  const [pushBusy, setPushBusy] = useState(false)
  const [filter, setFilter] = useState<Filter>('all')

  const refresh = useCallback(async () => {
    if (!id) return
    try {
      setJob(await api.getJob(id))
      setError('')
    } catch (exc) {
      setError((exc as Error).message)
    }
  }, [id])

  useEffect(() => {
    if (!id) return
    let cancelled = false
    api
      .getJob(id)
      .then((data) => {
        if (!cancelled) setJob(data)
      })
      .catch((exc: Error) => {
        if (!cancelled) setError(exc.message)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  // Only poll while something is running in the background.
  const busy = job ? BUSY_JOB_STATUSES.has(job.status) : false
  useEffect(() => {
    if (!busy) return
    const timer = window.setInterval(() => void refresh(), 2000)
    return () => window.clearInterval(timer)
  }, [busy, refresh])

  function updateDocument(updated: DocumentItem) {
    setJob((current) =>
      current
        ? {
            ...current,
            documents: current.documents.map((doc) =>
              doc.id === updated.id ? updated : doc,
            ),
          }
        : current,
    )
  }

  async function approveAll() {
    if (!id) return
    try {
      setJob(await api.approveAll(id))
    } catch (exc) {
      setError((exc as Error).message)
    }
  }

  async function push(dryRun: boolean, approvedCount: number) {
    if (!id) return
    if (
      !dryRun &&
      !window.confirm(`Send ${plural(approvedCount, 'approved document')} to Paperless now?`)
    ) {
      return
    }
    setPushBusy(true)
    setPushReport(null)
    setError('')
    try {
      setPushReport(await api.push(id, dryRun))
      await refresh()
    } catch (exc) {
      setError((exc as Error).message)
      await refresh() // e.g. a send already running in another tab
    } finally {
      setPushBusy(false)
    }
  }

  async function removeJob() {
    if (!id || !window.confirm('Delete this upload and all of its files?')) return
    try {
      await api.deleteJob(id)
      navigate('/')
    } catch (exc) {
      setError((exc as Error).message)
    }
  }

  if (!id) return null
  if (!job) {
    return (
      <div className="stack">
        {error ? (
          <p className="alert err" role="alert">
            {error}
          </p>
        ) : (
          <div className="placeholder-box">Loading…</div>
        )}
      </div>
    )
  }

  const docs = job.documents
  const counts: Record<Filter, number> = {
    all: docs.length,
    proposed: docs.filter((doc) => doc.review_status === 'proposed').length,
    approved: docs.filter((doc) => doc.review_status === 'approved').length,
    rejected: docs.filter((doc) => doc.review_status === 'rejected').length,
  }
  const pushed = docs.filter((doc) => doc.push_status === 'pushed').length
  const reviewed = counts.approved + counts.rejected
  const reviewShare = counts.all ? reviewed / counts.all : 0
  const pushing = job.status === 'pushing'
  const status = jobStatus(job.status)
  // Keep each document's number stable regardless of the active filter.
  const numbered = docs.map((doc, index) => ({ doc, number: index + 1 }))
  const visible =
    filter === 'all' ? numbered : numbered.filter(({ doc }) => doc.review_status === filter)

  return (
    <div className="stack">
      <nav className="crumb">
        <Link to="/">
          <ChevronLeft /> Process
        </Link>
      </nav>

      <header className="job-head">
        <h1>{job.filename}</h1>
        <Badge tone={status.tone}>{status.label}</Badge>
      </header>

      <div className="grid">
        <div className="primary">
          {job.warning ? <p className="alert warn">{job.warning}</p> : null}
          {job.error ? (
            <p className="alert err" role="alert">
              {job.error}
            </p>
          ) : null}
          {error ? (
            <p className="alert err" role="alert">
              {error}
            </p>
          ) : null}

          {docs.length === 0 ? (
            <div className="placeholder-box">
              {job.status === 'failed'
                ? 'Processing failed. See the error above.'
                : 'Preparing documents… this page updates by itself.'}
            </div>
          ) : (
            <>
              <div className="seg filter-seg" role="tablist" aria-label="Filter documents">
                {FILTERS.map((item) => (
                  <button
                    key={item.value}
                    role="tab"
                    aria-selected={filter === item.value}
                    onClick={() => setFilter(item.value)}
                  >
                    {item.label}
                    <span className="count mono">{counts[item.value]}</span>
                  </button>
                ))}
              </div>

              <div className="doc-list">
                {visible.length === 0 ? (
                  <div className="placeholder-box">
                    {filter === 'proposed'
                      ? 'All done – nothing left to review.'
                      : 'No documents in this view.'}
                  </div>
                ) : (
                  visible.map(({ doc, number }) => (
                    <DocumentCard
                      key={doc.id}
                      jobId={job.id}
                      index={number}
                      document={doc}
                      onSaved={updateDocument}
                    />
                  ))
                )}
              </div>
            </>
          )}
        </div>

        <aside className="side">
          <section className="card">
            <h2>Summary</h2>
            <div className="metrics">
              <div className="metric">
                <div className="v">{job.page_count}</div>
                <div className="k">pages</div>
              </div>
              <div className="metric">
                <div className="v">{counts.all}</div>
                <div className="k">documents</div>
              </div>
              <div className={`metric${counts.all && counts.approved === counts.all ? ' is-ok' : ''}`}>
                <div className="v">{counts.approved}</div>
                <div className="k">approved</div>
              </div>
              <div className={`metric${pushed ? ' is-ok' : ''}`}>
                <div className="v">{pushed}</div>
                <div className="k">in Paperless</div>
              </div>
            </div>

            {busy || job.status === 'failed' ? (
              <div aria-live="polite">
                <div
                  className={`progress${busy ? ' is-running' : ''}`}
                  role="progressbar"
                  aria-valuenow={job.progress}
                  aria-valuemin={0}
                  aria-valuemax={100}
                >
                  <div
                    className="bar"
                    style={{ transform: `scaleX(${job.progress / 100})` }}
                  />
                </div>
                <div className="progress-label mono">
                  <span>{job.stage}</span>
                  <span>{job.progress}%</span>
                </div>
              </div>
            ) : counts.all ? (
              <div>
                <div className="progress">
                  <div
                    className="bar is-review"
                    style={{ transform: `scaleX(${reviewShare})` }}
                  />
                </div>
                <div className="progress-label mono">
                  <span>reviewed</span>
                  <span>
                    {reviewed}/{counts.all}
                  </span>
                </div>
              </div>
            ) : null}
          </section>

          {counts.all ? (
            <section className="card">
              <h2>Export</h2>
              <div className="action-stack">
                <button
                  className="btn btn-ghost"
                  disabled={counts.proposed === 0}
                  onClick={() => void approveAll()}
                >
                  <CheckIcon /> Approve all remaining
                  {counts.proposed ? <span className="mono"> ({counts.proposed})</span> : null}
                </button>
                <div className="two">
                  <a className="btn btn-ghost" href={api.exportUrl(job.id)} download>
                    <DownloadIcon /> ZIP
                  </a>
                  <button
                    className="btn btn-ghost"
                    disabled={pushBusy || pushing || counts.approved === 0}
                    onClick={() => void push(true, counts.approved)}
                  >
                    Dry run
                  </button>
                </div>
                <button
                  className="btn"
                  disabled={pushBusy || pushing || counts.approved === 0}
                  onClick={() => void push(false, counts.approved)}
                >
                  {pushBusy || pushing ? (
                    <>
                      <span className="spinner" aria-hidden="true" /> Sending…
                    </>
                  ) : (
                    <>
                      <SendIcon /> Send to Paperless
                    </>
                  )}
                </button>
              </div>
              {counts.approved === 0 ? (
                <p className="hint">Approve documents to send them.</p>
              ) : null}

              {pushReport ? (
                <div className="report">
                  <div className="report-head">
                    <b>{pushReport.dry_run ? 'Dry run result' : 'Push started'}</b>
                    <button
                      className="icon-btn"
                      onClick={() => setPushReport(null)}
                      aria-label="Close result"
                    >
                      <XIcon />
                    </button>
                  </div>
                  {pushReport.documents.length === 0 ? (
                    <p className="hint">Sending in the background…</p>
                  ) : (
                    <ul className="report-list">
                      {pushReport.documents.map((result) => (
                        <li key={result.document_id || result.filename}>
                          <span className={`report-dot ${result.ok ? 'ok' : 'err'}`} />
                          <span className="report-text">
                            <span className="report-file">{result.filename}</span>
                            <span className="hint">{result.message}</span>
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ) : null}
            </section>
          ) : null}

          <button className="text-btn danger" onClick={() => void removeJob()}>
            <TrashIcon /> Delete upload
          </button>
        </aside>
      </div>
    </div>
  )
}

export default JobPage
