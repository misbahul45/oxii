import type { ZodType } from 'zod'

const REQUEST_ID_PATTERN = /^[A-Za-z0-9_-]{8,128}$/
const MAX_JSON_BODY_BYTES = 65_536

export const NO_STORE_HEADERS = {
  'Cache-Control': 'no-store, no-cache, must-revalidate',
  Pragma: 'no-cache',
} as const

export function getRequestId(request: Request): string {
  const incoming = request.headers.get('x-request-id')?.trim()
  if (incoming && REQUEST_ID_PATTERN.test(incoming)) return incoming
  return crypto.randomUUID()
}

export function jsonResponse<T>(body: T, status = 200, requestId?: string): Response {
  const headers = new Headers({ 'Content-Type': 'application/json', ...NO_STORE_HEADERS })
  if (requestId) headers.set('x-request-id', requestId)
  return new Response(JSON.stringify(body), { status, headers })
}

export function errorResponse(
  status: number,
  code: string,
  message: string,
  requestId: string,
): Response {
  return jsonResponse(
    { error: { code, message }, request_id: requestId },
    status,
    requestId,
  )
}

export type ParseResult<T> = { ok: true; data: T } | { ok: false; response: Response }

export async function parseJsonBody<T>(
  request: Request,
  schema: ZodType<T>,
  requestId: string,
): Promise<ParseResult<T>> {
  const contentLength = request.headers.get('content-length')
  if (contentLength) {
    const size = Number.parseInt(contentLength, 10)
    if (Number.isFinite(size) && size > MAX_JSON_BODY_BYTES) {
      return {
        ok: false,
        response: errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Request body is too large', requestId),
      }
    }
  }
  let raw: string
  try {
    raw = await request.text()
  } catch {
    return {
      ok: false,
      response: errorResponse(400, 'INVALID_BODY', 'Request body could not be read', requestId),
    }
  }
  if (Buffer.byteLength(raw, 'utf8') > MAX_JSON_BODY_BYTES) {
    return {
      ok: false,
      response: errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Request body is too large', requestId),
    }
  }
  let parsed: unknown
  try {
    parsed = JSON.parse(raw)
  } catch {
    return {
      ok: false,
      response: errorResponse(400, 'INVALID_JSON', 'Request body must be valid JSON', requestId),
    }
  }
  const result = schema.safeParse(parsed)
  if (!result.success) {
    const firstIssue = result.error.issues[0]?.message ?? 'Request validation failed'
    return {
      ok: false,
      response: errorResponse(400, 'VALIDATION_ERROR', firstIssue, requestId),
    }
  }
  return { ok: true, data: result.data }
}

export function parseSearchParams<T>(
  request: Request,
  schema: ZodType<T>,
  requestId: string,
): ParseResult<T> {
  const url = new URL(request.url)
  const raw: Record<string, string> = {}
  for (const [key, value] of url.searchParams.entries()) {
    if (!(key in raw)) raw[key] = value
  }
  const result = schema.safeParse(raw)
  if (!result.success) {
    const firstIssue = result.error.issues[0]?.message ?? 'Invalid query parameters'
    return {
      ok: false,
      response: errorResponse(400, 'INVALID_QUERY', firstIssue, requestId),
    }
  }
  return { ok: true, data: result.data }
}
