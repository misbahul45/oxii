import { z } from 'zod'
import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { readIdempotencyKey } from '@/lib/api/idempotency'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { readUpload } from '@/features/uploads/server'
import { slug, receipt, history, correction } from '@/features/multimodal/schema'

const search = z.strictObject({ workspace_slug: slug })
async function forward(request: Request, key?: string) {
  const id = getRequestId(request)
  const parsed = parseSearchParams(request, search, id)
  if (!parsed.ok) return parsed.response
  try {
    const session = await getSession()
    if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Silakan masuk kembali.', id)
    const form = new FormData()
    if (key) {
      const file = await readUpload(request)
      if (!['image/jpeg', 'image/png'].includes(file.type))
        return errorResponse(415, 'INVALID_MEDIA_TYPE', 'Gunakan JPEG atau PNG.', id)
      form.set('file', file, 'receipt')
      form.set('workspace_slug', parsed.data.workspace_slug)
    }
    const result = await backendFetch<unknown>(
      key
        ? '/api/v1/multimodal/requests'
        : '/api/v1/multimodal?' + new URLSearchParams(parsed.data),
      {
        backendToken: session.token,
        ...(key
          ? { method: 'POST', body: form, headers: { 'Idempotency-Key': key }, timeoutMs: 11000 }
          : {}),
      },
    )
    return checked(result.data, key ? receipt : history, result.requestId ?? id)
  } catch (error) {
    return handleRouteError(error, id)
  }
}
function checked(value: unknown, schema: z.ZodType, id: string) {
  const parsed = schema.safeParse(value)
  if (!parsed.success)
    return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Pratinjau tidak valid.', id)
  return jsonResponse({ data: parsed.data, request_id: id }, 200, id)
}
export function GET(request: Request) {
  return forward(request)
}
export async function POST(request: Request) {
  if (request.headers.get('content-type')?.startsWith('multipart/form-data')) {
    const id = getRequestId(request)
    if (!isSameOriginRequest(request))
      return errorResponse(403, 'CSRF_REJECTED', 'Permintaan ditolak.', id)
    const key = readIdempotencyKey(request.headers)
    if (!key)
      return errorResponse(400, 'IDEMPOTENCY_KEY_REQUIRED', 'Kunci operasi wajib diisi.', id)
    return forward(request, key)
  }
  return handleIdempotentMutation({
    request,
    schema: correction,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session)
        return errorResponse(401, 'UNAUTHENTICATED', 'Silakan masuk kembali.', requestId)
      const { document_id, ...fields } = body
      const result = await backendFetch<unknown>(
        '/api/v1/documents/' + document_id + '/corrections',
        {
          backendToken: session.token,
          method: 'POST',
          headers: { 'Idempotency-Key': idempotencyKey },
          body: fields,
        },
      )
      return checked(result.data, receipt, result.requestId ?? requestId)
    },
  })
}
