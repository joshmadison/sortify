import type { PushStatus, ReviewStatus } from './types'

export type Tone = 'ok' | 'warn' | 'err' | 'info' | 'neutral' | 'accent'

export const JOB_STATUS: Record<string, { label: string; tone: Tone }> = {
  queued: { label: 'Queued', tone: 'neutral' },
  processing: { label: 'Processing', tone: 'warn' },
  review: { label: 'In review', tone: 'accent' },
  pushing: { label: 'Sending', tone: 'warn' },
  pushed: { label: 'In Paperless', tone: 'ok' },
  push_failed: { label: 'Push failed', tone: 'err' },
  failed: { label: 'Failed', tone: 'err' },
}

/** Job states in which work is running in the background. */
export const BUSY_JOB_STATUSES = new Set(['queued', 'processing', 'pushing'])

export const REVIEW_STATUS: Record<ReviewStatus, { label: string; tone: Tone }> = {
  proposed: { label: 'Suggested', tone: 'neutral' },
  approved: { label: 'Approved', tone: 'ok' },
  rejected: { label: 'Rejected', tone: 'err' },
}

export const PUSH_STATUS: Record<PushStatus, { label: string; tone: Tone }> = {
  not_pushed: { label: 'Not sent', tone: 'neutral' },
  pushing: { label: 'Sending', tone: 'warn' },
  pushed: { label: 'In Paperless', tone: 'ok' },
  failed: { label: 'Push failed', tone: 'err' },
}

export function jobStatus(status: string): { label: string; tone: Tone } {
  return JOB_STATUS[status] ?? { label: status, tone: 'neutral' }
}

export function formatDateTime(value: string): string {
  if (!value) return '–'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
}

export function plural(count: number, singular: string, pluralForm = `${singular}s`) {
  return `${count} ${count === 1 ? singular : pluralForm}`
}

/** Two-digit step number: 1 → "01". */
export function stepNo(index: number): string {
  return String(index).padStart(2, '0')
}
