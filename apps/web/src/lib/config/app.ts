export const APP_NAME = 'OXII'
export const APP_DESCRIPTION = 'Orchestrated eXecution & Iterative Intelligence'
export const SESSION_COOKIE_NAME = 'oxii_session'
export const DEFAULT_PAGE_SIZE = 10
export const JOB_POLL_INTERVAL_MS = 2000
export const DASHBOARD_POLL_INTERVAL_MS = 15_000
export const MAX_TASK_CHARS = 4000
export const API_REQUEST_TIMEOUT_MS = 8000
export const REGISTRATION_REQUEST_TIMEOUT_MS = 30_000
export const TERMINAL_JOB_STATUSES = [
  'completed',
  'failed',
  'cancelled',
  'dispatch_failed',
] as const
export const ACTIVE_JOB_STATUSES = [
  'queued',
  'dispatching',
  'running',
  'awaiting_approval',
  'retrying',
] as const
export const PASSWORD_MIN_CHARS = 12
export const PASSWORD_MAX_CHARS = 128
export const AUTH_TOKEN_MIN_CHARS = 16
export const AUTH_TOKEN_MAX_CHARS = 256
