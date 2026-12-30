import 'server-only'

import { getServerConfig } from '@/lib/env'

export class BackendError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId: string | null

  constructor(input: { status: number; code: string; message: string; requestId?: string | null }) {
    super(input.message)
    this.name = 'BackendError'
    this.status = input.status
    this.code = input.code
    this.requestId = input.requestId ?? null
  }
}

export type BackendFetchOptions = {
  method?: 'GET' | 'POST' | 'PATCH'
  body?: unknown
  backendToken?: string
  timeoutMs?: number
  headers?: Record<string, string>
}

export type BackendResult<T> = {
  data: T
  status: number
  requestId: string | null
}

function assertRelativePath(path: string): void {
  if (
    !path.startsWith('/') ||
    path.startsWith('//') ||
    path.includes('://') ||
    path.includes('..')
  ) {
    throw new Error('Backend path must be an allowlisted relative path')
  }
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return null
  return value as Record<string, unknown>
}

function extractRequestId(
  request: Request | Response,
  body: Record<string, unknown> | null,
): string | null {
  const headerValue = request.headers.get('x-request-id')?.trim()
  if (headerValue && /^[A-Za-z0-9_-]{8,128}$/.test(headerValue)) return headerValue
  const bodyValue = body?.request_id
  if (typeof bodyValue === 'string' && /^[A-Za-z0-9_-]{8,128}$/.test(bodyValue)) return bodyValue
  return null
}

function safeErrorCode(code: unknown, fallback: string): string {
  if (typeof code === 'string' && /^[A-Z0-9_]{2,64}$/.test(code)) return code
  return fallback
}

function timeoutSignal(ms: number): AbortSignal {
  return AbortSignal.timeout(ms)
}

function isTimeoutError(error: unknown): boolean {
  if (!(error instanceof Error)) return false
  return error.name === 'TimeoutError' || error.name === 'AbortError'
}

export async function backendFetch<T>(
  path: string,
  options: BackendFetchOptions = {},
): Promise<BackendResult<T>> {
  assertRelativePath(path)
  const config = getServerConfig()
  const method = options.method ?? 'GET'
  const headers = new Headers({ Accept: 'application/json' })
  if (options.backendToken) headers.set('Authorization', `Bearer ${options.backendToken}`)
  if (config.internalApiSecret) headers.set('x-internal-api-secret', config.internalApiSecret)
  const { body } = options
  let payload: BodyInit | undefined
  if (body instanceof FormData) {
    const encoded = new Response(body)
    const contentType = encoded.headers.get('content-type')
    if (!contentType) throw new Error('Missing multipart boundary')
    headers.set('Content-Type', contentType)
    payload = await encoded.arrayBuffer()
  } else if (body !== undefined) {
    headers.set('Content-Type', 'application/json')
    payload = JSON.stringify(body)
  }
  for (const [key, value] of Object.entries(options.headers ?? {})) {
    headers.set(key, value)
  }

  let response: Response
  try {
    response = await fetch(`${config.apiUrl}${path}`, {
      method,
      headers,
      body: payload,
      signal: timeoutSignal(options.timeoutMs ?? config.timeoutMs),
      cache: 'no-store',
    })
  } catch (error) {
    if (isTimeoutError(error)) {
      throw new BackendError({
        status: 504,
        code: 'UPSTREAM_TIMEOUT',
        message: 'The upstream service did not respond in time',
      })
    }
    throw new BackendError({
      status: 503,
      code: 'UPSTREAM_UNAVAILABLE',
      message: 'The upstream service is unavailable',
    })
  }

  const rawText = await response.text().catch(() => '')
  let parsed: unknown = null
  if (rawText) {
    try {
      parsed = JSON.parse(rawText)
    } catch {
      parsed = null
    }
  }
  const record = asRecord(parsed)
  const requestId = extractRequestId(response, record)

  if (!response.ok) {
    const errorRecord = asRecord(record?.error)
    const rawMessage = errorRecord?.message
    const upstreamCode = safeErrorCode(
      errorRecord?.code,
      response.status >= 500 ? 'UPSTREAM_ERROR' : 'UPSTREAM_REJECTED',
    )
    const isServerError = response.status >= 500
    const message = isServerError
      ? 'The upstream service returned an error'
      : typeof rawMessage === 'string' && rawMessage.trim().length > 0
        ? rawMessage.trim().slice(0, 280)
        : 'The upstream service rejected the request'
    throw new BackendError({
      status: response.status,
      code: upstreamCode,
      message,
      requestId,
    })
  }

  if (response.status === 204 || rawText.length === 0) {
    return { data: undefined as T, status: response.status, requestId }
  }
  if (record === null) {
    throw new BackendError({
      status: 502,
      code: 'UPSTREAM_INVALID_RESPONSE',
      message: 'The upstream service returned an unexpected response',
      requestId,
    })
  }
  const data = 'data' in record ? (record.data as T) : (parsed as T)
  return { data, status: response.status, requestId }
}
