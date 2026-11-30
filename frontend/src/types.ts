export type ReviewStatus = 'proposed' | 'approved' | 'rejected'
export type PushStatus = 'not_pushed' | 'pushing' | 'pushed' | 'failed'

export interface JobSummary {
  id: string
  filename: string
  status: string
  stage: string
  progress: number
  page_count: number
  warning: string
  error: string
  created_at: string
  updated_at: string
}

export interface DocumentItem {
  id: string
  job_id: string
  page_start: number
  page_end: number
  title: string
  correspondent: string
  document_type: string
  document_date: string
  amount: string
  due_date: string
  tags: string[]
  summary: string
  notes: string
  storage_path: string
  reference: string
  receipt_number: string
  sphere: string
  branch: string
  payment_status: string
  completeness: string
  confidence: number
  review_status: ReviewStatus
  push_status: PushStatus
  paperless_task_id: string
  paperless_document_id: string
  error: string
  created_at: string
  updated_at: string
}

export interface Job extends JobSummary {
  documents: DocumentItem[]
}

export interface AISettings {
  provider: 'openai_compatible' | 'ollama'
  base_url: string
  model: string
  temperature: number
  api_key_set: boolean
  system_prompt: string
  system_prompt_is_default: boolean
  default_system_prompt: string
  output_format: string
}

export interface PaperlessSettings {
  url: string
  create_missing: boolean
  default_tags: string[]
  token_set: boolean
  custom_field_names: string[]
}

export interface Settings {
  ai: AISettings
  paperless: PaperlessSettings
}

export interface TestResult {
  ok: boolean
  message: string
}

export interface PushDocumentResult {
  document_id: string
  filename: string
  ok: boolean
  message: string
  task_id: string
  paperless_document_id: string
}

export interface PushReport {
  ok: boolean
  dry_run: boolean
  documents: PushDocumentResult[]
}
