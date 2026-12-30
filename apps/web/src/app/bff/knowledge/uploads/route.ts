import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'
import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { readIdempotencyKey } from '@/lib/api/idempotency'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

const MAX_UPLOAD_BYTES = 5 * 1024 * 1024
const MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 65_536
const UPLOAD_PATH = '/api/v1/knowledge/uploads'

const uploadFormSchema = z.object({
  workspace_slug: knowledgeWorkspaceSlugSchema,
  document_id: z.uuid(),
  subject: z.string().trim().min(1, 'Subjek wajib diisi').max(150, 'Maksimal 150 karakter'),
  version: z.coerce.number().int().min(1, 'Versi minimal 1'),
})

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)

  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }

  const idempotencyKey = readIdempotencyKey(request.headers)
  if (!idempotencyKey) {
    return errorResponse(
      400,
      'IDEMPOTENCY_KEY_REQUIRED',
      'Idempotency-Key must be a UUID',
      requestId,
    )
  }

  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }

  const contentType = request.headers.get('content-type') ?? ''
  if (!contentType.startsWith('multipart/form-data')) {
    return errorResponse(415, 'UNSUPPORTED_MEDIA_TYPE', 'Expected multipart/form-data', requestId)
  }

  const contentLength = request.headers.get('content-length')
  if (contentLength) {
    const size = Number.parseInt(contentLength, 10)
    if (Number.isFinite(size) && size > MAX_REQUEST_BYTES) {
      return errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Request body is too large', requestId)
    }
  }

  let size = 0
  const limited = request.body?.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, controller) {
        size += chunk.byteLength
        if (size > MAX_REQUEST_BYTES) throw new RangeError('Request body is too large')
        controller.enqueue(chunk)
      },
    }),
  )
  let form: FormData
  try {
    form = await new Response(limited, { headers: { 'Content-Type': contentType } }).formData()
  } catch {
    if (size > MAX_REQUEST_BYTES) {
      return errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Request body is too large', requestId)
    }
    return errorResponse(400, 'VALIDATION_ERROR', 'Invalid multipart body', requestId)
  }

  try {
    const file = form.get('file')
    if (!(file instanceof File) || file.size === 0 || file.name.trim().length === 0) {
      return errorResponse(
        400,
        'VALIDATION_ERROR',
        'A non-empty source file is required',
        requestId,
      )
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      return errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Knowledge document is too large', requestId)
    }
    const parsed = uploadFormSchema.safeParse({
      workspace_slug: form.get('workspace_slug'),
      document_id: form.get('document_id'),
      subject: form.get('subject'),
      version: form.get('version'),
    })
    if (!parsed.success) {
      const message = parsed.error.issues[0]?.message ?? 'Invalid form fields'
      return errorResponse(400, 'VALIDATION_ERROR', message, requestId)
    }

    const upstream = new FormData()
    upstream.set('workspace_slug', parsed.data.workspace_slug)
    upstream.set('document_id', parsed.data.document_id)
    upstream.set('subject', parsed.data.subject)
    upstream.set('version', String(parsed.data.version))
    upstream.set('file', file, file.name)

    const result = await backendFetch<unknown>(UPLOAD_PATH, {
      method: 'POST',
      backendToken: session.token,
      headers: { 'Idempotency-Key': idempotencyKey },
      body: upstream,
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      result.status,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
