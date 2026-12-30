export class BffError extends Error {
  readonly status: number
  readonly code: string

  constructor(input: { status: number; code: string; message: string }) {
    super(input.message)
    this.name = 'BffError'
    this.status = input.status
    this.code = input.code
  }
}

export type BffRequestOptions = {
  method?: 'GET' | 'POST' | 'PATCH'
  body?: unknown
  headers?: Record<string, string>
  redirectOnUnauthorized?: boolean
}

type ErrorEnvelope = {
  error?: { code?: unknown; message?: unknown }
}

function extractError(payload: unknown): { code: string; message: string } {
  const envelope = typeof payload === 'object' && payload !== null ? (payload as ErrorEnvelope) : {}
  const code =
    typeof envelope.error?.code === 'string' && /^[A-Z0-9_]+$/.test(envelope.error.code)
      ? envelope.error.code
      : 'REQUEST_FAILED'
  const message =
    typeof envelope.error?.message === 'string' && envelope.error.message.trim().length > 0
      ? envelope.error.message.trim()
      : 'Request failed. Please try again.'
  return { code, message }
}

function redirectToLogin(): void {
  if (typeof window === 'undefined') return
  if (window.location.pathname === '/login') return
  window.location.assign('/login')
}

export async function bffRequest<T>(path: string, options: BffRequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json', ...options.headers }
  const { body } = options
  const multipart = body instanceof FormData
  if (options.body !== undefined && !multipart) headers['Content-Type'] = 'application/json'
  let response: Response
  try {
    response = await fetch(path, {
      method: options.method ?? 'GET',
      headers,
      body: multipart ? body : JSON.stringify(body),
      credentials: 'same-origin',
      cache: 'no-store',
      signal: AbortSignal.timeout(12_000),
    })
  } catch {
    throw new BffError({
      status: 503,
      code: 'NETWORK_ERROR',
      message: 'Unable to reach the OXII server. Check your connection and try again.',
    })
  }

  let payload: unknown = null
  const text = await response.text().catch(() => '')
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    const { code, message } = extractError(payload)
    if (response.status === 401 && options.redirectOnUnauthorized) {
      redirectToLogin()
    }
    throw new BffError({ status: response.status, code, message })
  }

  if (typeof payload === 'object' && payload !== null && 'data' in payload) {
    return (payload as { data: T }).data
  }
  return payload as T
}
