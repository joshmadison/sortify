import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../api'
import { LogoMark } from '../components/Icons'

const STEPS = [
  {
    title: 'Upload',
    text: 'Scan a whole binder into one PDF and drop it on the Process page. Duplex scans work best; pages without a text layer are read with OCR.',
  },
  {
    title: 'Suggest',
    text: 'Sortify finds where each document starts and ends and suggests title, correspondent, type, date, amount and due date. Without an AI endpoint, every page becomes its own document.',
  },
  {
    title: 'Review',
    text: 'Check each suggestion next to its page images. Fix page ranges and fields, then approve or reject.',
  },
  {
    title: 'Export or send',
    text: 'Download a ZIP with one PDF and one TXT per document, or send approved documents to Paperless-ngx. Nothing is sent to Paperless-ngx without your approval.',
  },
]

const FIELD_TYPES: Record<string, string> = {
  Amount: 'Monetary',
  'Due date': 'Date',
}

function InfoPage() {
  const { hash } = useLocation()
  const [fieldNames, setFieldNames] = useState<string[]>([])

  useEffect(() => {
    api
      .getSettings()
      .then((settings) => setFieldNames(settings.paperless.custom_field_names))
      .catch(() => setFieldNames([]))
  }, [])

  // Deep links such as /info#paperless scroll to their section.
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView()
  }, [hash])

  return (
    <div className="stack narrow info">
      <header className="info-hero">
        <LogoMark className="info-mark" />
        <h1>Paperwork, in order.</h1>
        <p className="lead">
          Sortify splits one scanned binder into reviewed, individual
          documents. AI does the first pass – you decide.
        </p>
      </header>

      <section className="info-section" aria-labelledby="how">
        <h2 id="how">How it works</h2>
        <ol className="steps">
          {STEPS.map((step, index) => (
            <li key={step.title}>
              <span className="step-no">{String(index + 1).padStart(2, '0')}</span>
              <div>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="info-section" aria-labelledby="data">
        <h2 id="data">Your data</h2>
        <ul className="info-list">
          <li>Sortify runs on this machine. Uploads, page images and exports stay in its local data folder.</li>
          <li>Only the extracted page text is sent – to the AI endpoint you configure. Use a local Ollama to keep everything on this machine.</li>
          <li>Paperless only receives documents you approved. Documents that were already sent are skipped.</li>
          <li>API keys and tokens are stored encrypted and never shown again.</li>
        </ul>
      </section>

      <section className="info-section" aria-labelledby="paperless">
        <h2 id="paperless">Connecting Paperless-ngx (optional)</h2>
        <ol className="info-list numbered">
          <li>In Paperless, open <i>My Profile</i> and create an API token.</li>
          <li>
            Enter the Paperless URL and token in <Link to="/settings">Settings</Link>{' '}
            and run <i>Test connection</i>.
          </li>
          <li>
            Create these custom fields in Paperless, with exactly these names.
            Values for fields that don't exist are skipped.
          </li>
        </ol>
        {fieldNames.length ? (
          <div className="field-table">
            {fieldNames.map((name) => (
              <div key={name}>
                <span className="mono">{name}</span>
                <span>{FIELD_TYPES[name] ?? 'Text or Select'}</span>
              </div>
            ))}
          </div>
        ) : null}
        <p className="info-note">
          Select fields are matched by option label. Turn on <i>Create missing
          metadata</i> to let Sortify create correspondents, document types, tags
          and storage paths. Run a dry run before the first real send.
        </p>
      </section>

      <section className="info-section" aria-labelledby="export">
        <h2 id="export">Export format</h2>
        <p className="info-note">One folder per year and correspondent, one PDF and one TXT with the suggested metadata per document:</p>
        <code className="path-sample">2026/Example City/2026-02-05_Example-City_Notice_Dog-tax-2026.pdf</code>
      </section>

      <section className="info-section" aria-labelledby="limits">
        <h2 id="limits">Good to know</h2>
        <ul className="info-list">
          <li>Suggestions are a first pass. Always review page ranges before approving.</li>
          <li>Large binders are analysed in blocks of 50 pages; a document crossing a block edge may be split. Fix it by editing the page range.</li>
          <li>Merging and splitting documents is done by editing page ranges for now.</li>
          <li>The AI instructions in Settings control document types, storage paths and tag conventions.</li>
        </ul>
      </section>
    </div>
  )
}

export default InfoPage
