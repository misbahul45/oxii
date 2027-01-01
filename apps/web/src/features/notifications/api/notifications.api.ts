import {
  notificationListDataSchema,
  notificationLookupDataSchema,
  notificationPreferencesDataSchema,
  notificationReadDataSchema,
  type MarkNotificationReadInput,
  type NotificationCategory,
  type NotificationListData,
  type NotificationPreferencesData,
  type NotificationReadData,
  type UpdateNotificationPreferencesInput,
} from '../schemas/notifications.schema'

export class NotificationsApiError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId: string | null

  constructor(input: { status: number; code: string; message: string; requestId?: string | null }) {
    super(input.message)
    this.name = 'NotificationsApiError'
    this.status = input.status
    this.code = input.code
    this.requestId = input.requestId ?? null
  }
}

async function parseEnvelope<T>(
  response: Response,
  parser: (value: unknown) => T,
): Promise<{ data: T; requestId: string | null }> {
  const payload = (await response.json().catch(() => null)) as Record<string, unknown> | null
  const requestId =
    (typeof payload?.request_id === 'string' ? payload.request_id : null) ??
    response.headers.get('x-request-id')

  if (!response.ok) {
    const errorObj =
      payload && typeof payload.error === 'object' && payload.error !== null
        ? (payload.error as Record<string, unknown>)
        : null
    const code = typeof errorObj?.code === 'string' ? errorObj.code : 'REQUEST_FAILED'
    const message =
      typeof errorObj?.message === 'string' ? errorObj.message : 'Permintaan notifikasi gagal'
    throw new NotificationsApiError({ status: response.status, code, message, requestId })
  }

  return { data: parser(payload?.data), requestId }
}

export async function fetchNotifications(params: {
  status?: 'all' | 'unread' | 'read'
  category?: NotificationCategory
  limit?: number
  offset?: number
}): Promise<NotificationListData> {
  const search = new URLSearchParams({
    limit: String(params.limit ?? 20),
    offset: String(params.offset ?? 0),
  })
  if (params.status) search.set('status', params.status)
  if (params.category) search.set('category', params.category)
  const response = await fetch(`/bff/notifications?${search.toString()}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => notificationListDataSchema.parse(raw))
  return parsed.data
}

export async function markNotificationRead(
  input: MarkNotificationReadInput,
  idempotencyKey: string,
): Promise<NotificationReadData> {
  const response = await fetch('/bff/notifications/requests', {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'Idempotency-Key': idempotencyKey,
    },
    body: JSON.stringify(input),
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => notificationReadDataSchema.parse(raw))
  return parsed.data
}

export async function fetchNotificationPreferences(): Promise<NotificationPreferencesData> {
  const response = await fetch('/bff/notifications/preferences', {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) =>
    notificationPreferencesDataSchema.parse(raw),
  )
  return parsed.data
}

export async function updateNotificationPreferences(
  input: UpdateNotificationPreferencesInput,
  idempotencyKey: string,
): Promise<NotificationPreferencesData> {
  const response = await fetch('/bff/notifications/preferences', {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'Idempotency-Key': idempotencyKey,
    },
    body: JSON.stringify(input),
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) =>
    notificationPreferencesDataSchema.parse(raw),
  )
  return parsed.data
}

export async function lookupNotificationRequest(requestId: string) {
  const response = await fetch(`/bff/notifications/requests/${encodeURIComponent(requestId)}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => notificationLookupDataSchema.parse(raw))
  return parsed.data
}
