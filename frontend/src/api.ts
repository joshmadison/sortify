import type {
  DocumentItem,
  Job,
  JobSummary,
  PushReport,
  Settings,
  TestResult,
} from './types'

const API_BASE = import.meta.env.VITE_API_BASE ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init)
  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const data = await response.json()
      if (typeof data?.detail === 'string') detail = data.detail
    } catch {
      // keep the status text
    }
    throw new Error(detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const api = {
  listJobs: () => request<JobSummary[]>('/api/jobs'),

  getJob: (id: string) => request<Job>(`/api/jobs/${id}`),

  uploadJob: async (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<Job>('/api/jobs', { method: 'POST', body: form })
  },

  deleteJob: (id: string) =>
    request<void>(`/api/jobs/${id}`, { method: 'DELETE' }),

  approveAll: (id: string) =>
    request<Job>(`/api/jobs/${id}/approve-all`, { method: 'POST' }),

  updateDocument: (id: string, patch: Record<string, unknown>) =>
    request<DocumentItem>(`/api/documents/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }),

  deleteDocument: (id: string) =>
    request<void>(`/api/documents/${id}`, { method: 'DELETE' }),

  pageUrl: (jobId: string, page: number) =>
    `${API_BASE}/api/jobs/${jobId}/pages/${page}`,

  exportUrl: (jobId: string) => `${API_BASE}/api/jobs/${jobId}/export`,

  push: (jobId: string, dryRun: boolean) =>
    request<PushReport>(`/api/jobs/${jobId}/push`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dry_run: dryRun }),
    }),

  getSettings: () => request<Settings>('/api/settings'),

  saveAI: (payload: {
    provider: 'openai_compatible' | 'ollama'
    base_url: string
    model: string
    temperature: number
    api_key?: string
    system_prompt?: string
  }) =>
    request<Settings>('/api/settings/ai', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  savePaperless: (payload: {
    url: string
    token?: string
    create_missing: boolean
    default_tags: string[]
  }) =>
    request<Settings>('/api/settings/paperless', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  testAI: () =>
    request<TestResult>('/api/settings/test/ai', { method: 'POST' }),

  testPaperless: () =>
    request<TestResult>('/api/settings/test/paperless', { method: 'POST' }),
}
