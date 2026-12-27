import { format, formatDistanceToNowStrict, parseISO } from 'date-fns'

const INVALID_DATE = 'Unknown'

function toDate(value: string | null | undefined): Date | null {
  if (!value) return null
  const parsed = parseISO(value)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

export function formatDateTime(value: string | null | undefined): string {
  const date = toDate(value)
  return date ? format(date, 'yyyy-MM-dd HH:mm:ss') : INVALID_DATE
}

export function formatDateTimeShort(value: string | null | undefined): string {
  const date = toDate(value)
  return date ? format(date, 'MMM d, HH:mm') : INVALID_DATE
}

export function formatDate(value: string | null | undefined): string {
  const date = toDate(value)
  return date ? format(date, 'MMM d, yyyy') : '—'
}

export function formatRelativeTime(value: string | null | undefined): string {
  const date = toDate(value)
  return date ? `${formatDistanceToNowStrict(date, { addSuffix: true })}` : INVALID_DATE
}

export function formatDurationMs(durationMs: number | null | undefined): string {
  if (durationMs === null || durationMs === undefined || !Number.isFinite(durationMs)) return '—'
  if (durationMs < 1000) return `${Math.max(0, Math.round(durationMs))} ms`
  const seconds = durationMs / 1000
  if (seconds < 60) return `${seconds.toFixed(1)} s`
  const minutes = Math.floor(seconds / 60)
  const remaining = Math.round(seconds % 60)
  return `${minutes}m ${remaining}s`
}

export function formatJobDuration(job: {
  started_at?: string | null
  completed_at?: string | null
  created_at?: string | null
  updated_at?: string | null
  timing?: { duration_ms?: number | null } | null
}): string {
  const measured = job.timing?.duration_ms
  if (measured !== null && measured !== undefined) return formatDurationMs(measured)
  const start = toDate(job.started_at ?? job.created_at)
  const end = toDate(job.completed_at ?? job.updated_at)
  if (!start || !end || end.getTime() < start.getTime()) return '—'
  return formatDurationMs(end.getTime() - start.getTime())
}

export function shortId(value: string, length = 8): string {
  return value.length > length ? value.slice(0, length) : value
}

export function truncateText(value: string, max = 120): string {
  const normalized = value.replace(/\s+/g, ' ').trim()
  if (normalized.length <= max) return normalized
  const limit = Math.max(0, max - 1)
  const shortened = normalized.slice(0, limit).replace(/\s+$/, '')
  return `${shortened}…`
}
