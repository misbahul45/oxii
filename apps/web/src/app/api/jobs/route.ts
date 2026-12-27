import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import {
  errorResponse,
  getRequestId,
  jsonResponse,
  parseJsonBody,
  parseSearchParams,
} from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import {
  createJobBodySchema,
  idempotencyKeySchema,
  jobListQuerySchema,
} from '@/lib/api/schemas'
import { getSession } from '@/lib/auth/session'
import type { JobAcceptedData, JobListData } from '@/lib/types/api'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const parsed = parseSearchParams(request, jobListQuerySchema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    const params = new URLSearchParams()
    params.set('page', String(parsed.data.page))
    params.set('page_size', String(parsed.data.page_size))
    if (parsed.data.status) params.set('status', parsed.data.status)
    const result = await backendFetch<JobListData>(`/api/v1/jobs?${params.toString()}`, {
      backendToken: session.token,
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }
  const parsed = await parseJsonBody(request, createJobBodySchema, requestId)
  if (!parsed.ok) return parsed.response

  const rawKey = request.headers.get('idempotency-key') ?? crypto.randomUUID()
  const keyResult = idempotencyKeySchema.safeParse(rawKey)
  if (!keyResult.success) {
    return errorResponse(
      400,
      'INVALID_IDEMPOTENCY_KEY',
      keyResult.error.issues[0]?.message ?? 'Invalid Idempotency-Key header',
      requestId,
    )
  }

  try {
    const result = await backendFetch<JobAcceptedData>('/api/v1/jobs', {
      method: 'POST',
      body: parsed.data,
      backendToken: session.token,
      headers: { 'Idempotency-Key': keyResult.data },
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      202,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
