import { useEffect, useRef, useState, type DragEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge'
import { ChevronRight, DocIcon, UploadIcon } from '../components/Icons'
import { BUSY_JOB_STATUSES, formatDateTime, jobStatus, plural } from '../labels'
import type { JobSummary } from '../types'

function isPdf(file: File) {
  return file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
}

function formatSize(bytes: number) {
  return `${(bytes / 1024 / 1024).toLocaleString('en-GB', { maximumFractionDigits: 1 })} MB`
}

function ProcessPage() {
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [jobs, setJobs] = useState<JobSummary[] | null>(null)
  const [dragging, setDragging] = useState(false)
  const [invalid, setInvalid] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  function loadJobs() {
    void api
      .listJobs()
      .then(setJobs)
      .catch((exc: Error) => setError(exc.message))
  }

  useEffect(loadJobs, [])

  // While a job is working, refresh the list quietly.
  const anyBusy = jobs?.some((job) => BUSY_JOB_STATUSES.has(job.status)) ?? false
  useEffect(() => {
    if (!anyBusy) return
    const timer = window.setInterval(loadJobs, 3000)
    return () => window.clearInterval(timer)
  }, [anyBusy])

  function choose(candidate: File | undefined | null) {
    setError('')
    setInvalid(false)
    if (!candidate) return
    if (!isPdf(candidate)) {
      setInvalid(true)
      setError('That is not a PDF.')
      return
    }
    setFile(candidate)
  }

  function onDrop(event: DragEvent<HTMLElement>) {
    event.preventDefault()
    setDragging(false)
    choose(event.dataTransfer.files?.[0])
  }

  async function upload() {
    if (!file) return
    setUploading(true)
    setError('')
    try {
      const job = await api.uploadJob(file)
      navigate(`/jobs/${job.id}`)
    } catch (exc) {
      setError((exc as Error).message)
      setUploading(false)
    }
  }

  const dropClass = [
    'drop',
    dragging ? 'is-over' : '',
    invalid ? 'is-invalid' : '',
    file ? 'has-file' : '',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div className="stack narrow">
      <h1 className="page-title">Process</h1>

      <section className="card upload-card" aria-label="Upload a PDF">
        <input
          ref={inputRef}
          id="pdf-input"
          className="visually-hidden"
          type="file"
          accept=".pdf,application/pdf"
          onChange={(event) => choose(event.target.files?.[0])}
        />
        <label
          htmlFor="pdf-input"
          className={dropClass}
          onDragOver={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragLeave={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
              setDragging(false)
            }
          }}
          onDrop={onDrop}
        >
          {file ? (
            <span className="fileinfo">
              <span className="ficon">
                <DocIcon />
              </span>
              <span className="ftext">
                <span className="fname">{file.name}</span>
                <span className="fmeta">{formatSize(file.size)}</span>
              </span>
              <span className="freplace">Replace</span>
            </span>
          ) : (
            <span className="placeholder">
              <span className="icon">
                <UploadIcon />
              </span>
              <span className="dt">
                <b>Drop a PDF here</b>
                <br />
                or click to browse
              </span>
            </span>
          )}
        </label>
        {file ? (
          <button className="btn" disabled={uploading} onClick={() => void upload()}>
            {uploading ? (
              <>
                <span className="spinner" aria-hidden="true" /> Uploading…
              </>
            ) : (
              'Process'
            )}
          </button>
        ) : null}
        {error ? (
          <p className="alert err" role="alert">
            {error}
          </p>
        ) : null}
      </section>

      {jobs && jobs.length ? (
        <section aria-labelledby="recent">
          <h2 id="recent" className="section-label">
            Recent
          </h2>
          <ul className="job-list">
            {jobs.map((job) => {
              const status = jobStatus(job.status)
              return (
                <li key={job.id}>
                  <Link className="job-row" to={`/jobs/${job.id}`}>
                    <span className="ficon">
                      <DocIcon />
                    </span>
                    <span className="job-main">
                      <span className="job-name">{job.filename}</span>
                      <span className="job-meta mono">
                        {plural(job.page_count, 'page')} · {formatDateTime(job.created_at)}
                        {BUSY_JOB_STATUSES.has(job.status) && job.stage
                          ? ` · ${job.stage}`
                          : ''}
                      </span>
                    </span>
                    <Badge tone={status.tone}>{status.label}</Badge>
                    <ChevronRight className="chev" />
                  </Link>
                </li>
              )
            })}
          </ul>
        </section>
      ) : jobs ? (
        <p className="quiet-note">
          Nothing processed yet. New here? <Link to="/info">See how it works</Link>.
        </p>
      ) : null}
    </div>
  )
}

export default ProcessPage
