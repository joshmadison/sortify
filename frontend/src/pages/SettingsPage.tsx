import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge'
import type { Settings } from '../types'

type Provider = 'openai_compatible' | 'ollama'

interface AIForm {
  provider: Provider
  base_url: string
  model: string
  temperature: number
  api_key: string
}

interface PaperlessForm {
  url: string
  token: string
  create_missing: boolean
  default_tags: string
}

interface Feedback {
  tone: 'ok' | 'err'
  text: string
}

const PROVIDERS: { value: Provider; label: string; placeholder: string }[] = [
  {
    value: 'openai_compatible',
    label: 'OpenAI-compatible',
    placeholder: 'https://api.openai.com/v1',
  },
  { value: 'ollama', label: 'Ollama', placeholder: 'http://localhost:11434' },
]

function FeedbackLine({ feedback }: { feedback: Feedback | null }) {
  if (!feedback) return null
  return (
    <p className={`alert ${feedback.tone}`} role="status">
      {feedback.text}
    </p>
  )
}

function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [ai, setAi] = useState<AIForm>({
    provider: 'openai_compatible',
    base_url: '',
    model: '',
    temperature: 0.1,
    api_key: '',
  })
  const [paperless, setPaperless] = useState<PaperlessForm>({
    url: '',
    token: '',
    create_missing: false,
    default_tags: '',
  })
  const [aiFeedback, setAiFeedback] = useState<Feedback | null>(null)
  const [paperlessFeedback, setPaperlessFeedback] = useState<Feedback | null>(null)
  const [busy, setBusy] = useState(false)
  const [prompt, setPrompt] = useState('')
  const [promptFeedback, setPromptFeedback] = useState<Feedback | null>(null)

  useEffect(() => {
    void api
      .getSettings()
      .then((loaded) => {
        setSettings(loaded)
        setPrompt(loaded.ai.system_prompt)
        setAi({
          provider: loaded.ai.provider,
          base_url: loaded.ai.base_url,
          model: loaded.ai.model,
          temperature: loaded.ai.temperature,
          api_key: '',
        })
        setPaperless({
          url: loaded.paperless.url,
          token: '',
          create_missing: loaded.paperless.create_missing,
          default_tags: loaded.paperless.default_tags.join(', '),
        })
      })
      .catch((exc: Error) => setAiFeedback({ tone: 'err', text: exc.message }))
  }, [])

  async function saveAI(showMessage = true) {
    setBusy(true)
    setAiFeedback(null)
    try {
      const updated = await api.saveAI({
        provider: ai.provider,
        base_url: ai.base_url,
        model: ai.model,
        temperature: Number(ai.temperature),
        api_key: ai.api_key || undefined,
      })
      setSettings(updated)
      setAi((current) => ({ ...current, api_key: '' }))
      if (showMessage) setAiFeedback({ tone: 'ok', text: 'AI settings saved.' })
      return true
    } catch (exc) {
      setAiFeedback({ tone: 'err', text: (exc as Error).message })
      return false
    } finally {
      setBusy(false)
    }
  }

  async function savePrompt() {
    setBusy(true)
    setPromptFeedback(null)
    try {
      const stored = settings?.ai
      const updated = await api.saveAI({
        provider: stored?.provider ?? ai.provider,
        base_url: stored?.base_url ?? ai.base_url,
        model: stored?.model ?? ai.model,
        temperature: stored?.temperature ?? Number(ai.temperature),
        system_prompt: prompt,
      })
      setSettings(updated)
      setPrompt(updated.ai.system_prompt)
      setPromptFeedback({
        tone: 'ok',
        text: updated.ai.system_prompt_is_default
          ? 'Prompt saved. Using the default instructions.'
          : 'Prompt saved. New uploads use your instructions.',
      })
    } catch (exc) {
      setPromptFeedback({ tone: 'err', text: (exc as Error).message })
    } finally {
      setBusy(false)
    }
  }

  async function testAI() {
    if (!(await saveAI(false))) return
    setBusy(true)
    try {
      const result = await api.testAI()
      setAiFeedback({ tone: result.ok ? 'ok' : 'err', text: result.message })
    } catch (exc) {
      setAiFeedback({ tone: 'err', text: (exc as Error).message })
    } finally {
      setBusy(false)
    }
  }

  async function savePaperless(showMessage = true) {
    setBusy(true)
    setPaperlessFeedback(null)
    try {
      const updated = await api.savePaperless({
        url: paperless.url,
        token: paperless.token || undefined,
        create_missing: paperless.create_missing,
        default_tags: paperless.default_tags
          .split(',')
          .map((tag) => tag.trim())
          .filter(Boolean),
      })
      setSettings(updated)
      setPaperless((current) => ({ ...current, token: '' }))
      if (showMessage) setPaperlessFeedback({ tone: 'ok', text: 'Paperless settings saved.' })
      return true
    } catch (exc) {
      setPaperlessFeedback({ tone: 'err', text: (exc as Error).message })
      return false
    } finally {
      setBusy(false)
    }
  }

  async function testPaperless() {
    if (!(await savePaperless(false))) return
    setBusy(true)
    try {
      const result = await api.testPaperless()
      setPaperlessFeedback({ tone: result.ok ? 'ok' : 'err', text: result.message })
    } catch (exc) {
      setPaperlessFeedback({ tone: 'err', text: (exc as Error).message })
    } finally {
      setBusy(false)
    }
  }

  const promptDirty = settings ? prompt !== settings.ai.system_prompt : false
  const promptIsDefault = settings
    ? prompt.trim() === settings.ai.default_system_prompt.trim()
    : true
  const provider = PROVIDERS.find((item) => item.value === ai.provider) ?? PROVIDERS[0]

  return (
    <div className="stack narrow">
      <h1 className="page-title">Settings</h1>

      <section className="card">
        <div className="card-head">
          <h2>
AI endpoint
          </h2>
          {settings ? (
            <Badge tone={settings.ai.api_key_set ? 'ok' : 'neutral'}>
              {settings.ai.api_key_set ? 'Key stored' : 'No key'}
            </Badge>
          ) : null}
        </div>

        <div className="field">
          <span className="label">Provider</span>
          <div className="seg" role="radiogroup" aria-label="Provider">
            {PROVIDERS.map((item) => (
              <button
                key={item.value}
                role="radio"
                aria-checked={ai.provider === item.value}
                onClick={() => setAi((current) => ({ ...current, provider: item.value }))}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        <fieldset className="group">
          <legend>Connection</legend>
          <div className="form-grid">
            <label className="field span-3">
              <span className="label">Base URL</span>
              <input
                className="mono"
                value={ai.base_url}
                placeholder={provider.placeholder}
                onChange={(event) =>
                  setAi((current) => ({ ...current, base_url: event.target.value }))
                }
              />
            </label>
            <label className="field span-2">
              <span className="label">Model</span>
              <input
                className="mono"
                value={ai.model}
                placeholder="Model name"
                onChange={(event) =>
                  setAi((current) => ({ ...current, model: event.target.value }))
                }
              />
            </label>
            <label className="field">
              <span className="label">Temperature</span>
              <input
                className="mono"
                type="number"
                min={0}
                max={1}
                step={0.1}
                value={ai.temperature}
                onChange={(event) =>
                  setAi((current) => ({
                    ...current,
                    temperature: Number(event.target.value),
                  }))
                }
              />
            </label>
            <label className="field span-3">
              <span className="label">API key</span>
              <input
                className="mono"
                type="password"
                autoComplete="off"
                value={ai.api_key}
                placeholder={
                  settings?.ai.api_key_set
                    ? 'Stored – leave empty to keep it'
                    : 'Paste your API key'
                }
                onChange={(event) =>
                  setAi((current) => ({ ...current, api_key: event.target.value }))
                }
              />
            </label>
          </div>
        </fieldset>

        <FeedbackLine feedback={aiFeedback} />
        <div className="btn-row end">
          <button className="btn btn-ghost btn-sm" disabled={busy} onClick={() => void testAI()}>
            Test connection
          </button>
          <button className="btn btn-sm" disabled={busy} onClick={() => void saveAI()}>
            Save
          </button>
        </div>
      </section>

      <section className="card">
        <div className="card-head">
          <h2>
AI instructions
          </h2>
          {settings ? (
            <Badge tone={promptIsDefault ? 'neutral' : 'accent'}>
              {promptIsDefault ? 'Default' : 'Custom'}
            </Badge>
          ) : null}
        </div>

        <label className="field">
          <span className="label prompt-label">
            System prompt
            <span className="mono text-3">{prompt.length.toLocaleString('en-GB')} chars</span>
          </span>
          <textarea
            className="prompt-editor mono"
            rows={18}
            spellCheck={false}
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
          />
        </label>

        {settings ? (
          <details className="format-details">
            <summary>Output format · appended automatically</summary>
            <pre className="mono">{settings.ai.output_format}</pre>
          </details>
        ) : null}

        <FeedbackLine feedback={promptFeedback} />
        <div className="btn-row end">
          {promptDirty ? <span className="dirty-note">Unsaved changes</span> : null}
          <button
            className="btn btn-ghost btn-sm"
            disabled={busy || !settings || prompt.trim() === settings.ai.default_system_prompt.trim()}
            onClick={() => settings && setPrompt(settings.ai.default_system_prompt)}
          >
            Reset to default
          </button>
          <button
            className="btn btn-sm"
            disabled={busy || !promptDirty}
            onClick={() => void savePrompt()}
          >
            Save prompt
          </button>
        </div>
      </section>

      <section className="card">
        <div className="card-head">
          <h2>
Paperless-ngx
          </h2>
          {settings ? (
            <Badge tone={settings.paperless.token_set ? 'ok' : 'neutral'}>
              {settings.paperless.token_set ? 'Token stored' : 'No token'}
            </Badge>
          ) : null}
        </div>

        <fieldset className="group">
          <legend>Connection</legend>
          <div className="form-grid">
            <label className="field span-3">
              <span className="label">Paperless URL</span>
              <input
                className="mono"
                value={paperless.url}
                placeholder="http://paperless.local:8000"
                onChange={(event) =>
                  setPaperless((current) => ({ ...current, url: event.target.value }))
                }
              />
            </label>
            <label className="field span-3">
              <span className="label">API token</span>
              <input
                className="mono"
                type="password"
                autoComplete="off"
                value={paperless.token}
                placeholder={
                  settings?.paperless.token_set
                    ? 'Stored – leave empty to keep it'
                    : 'Paste your Paperless API token'
                }
                onChange={(event) =>
                  setPaperless((current) => ({ ...current, token: event.target.value }))
                }
              />
            </label>
          </div>
        </fieldset>

        <fieldset className="group">
          <legend>Import</legend>
          <div className="form-grid">
            <label className="field span-3">
              <span className="label">Default tags</span>
              <input
                value={paperless.default_tags}
                placeholder="Comma-separated, e.g. Source/Sortify"
                onChange={(event) =>
                  setPaperless((current) => ({
                    ...current,
                    default_tags: event.target.value,
                  }))
                }
              />
            </label>
          </div>
          <label className="toggle-row">
            <span>
              <b>Create missing metadata</b>
              <small className="hint-inline">
                Correspondents, types, tags and storage paths
              </small>
            </span>
            <input
              type="checkbox"
              role="switch"
              className="switch"
              checked={paperless.create_missing}
              onChange={(event) =>
                setPaperless((current) => ({
                  ...current,
                  create_missing: event.target.checked,
                }))
              }
            />
          </label>
        </fieldset>

        {settings ? (
          <details className="format-details">
            <summary>Custom fields · create these in Paperless</summary>
            <p className="hint">
              <Link to="/info#paperless">Setup guide</Link>
            </p>
            <div className="chip-list">
              {settings.paperless.custom_field_names.map((name) => (
                <span key={name} className="chip mono">
                  {name}
                </span>
              ))}
            </div>
          </details>
        ) : null}

        <FeedbackLine feedback={paperlessFeedback} />
        <div className="btn-row end">
          <button
            className="btn btn-ghost btn-sm"
            disabled={busy}
            onClick={() => void testPaperless()}
          >
            Test connection
          </button>
          <button className="btn btn-sm" disabled={busy} onClick={() => void savePaperless()}>
            Save
          </button>
        </div>
      </section>
    </div>
  )
}

export default SettingsPage
