import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { readIdempotencyKey } from '@/lib/api/idempotency'
import { handleRouteError, RouteError } from '@/lib/api/route-error'
import { clearSessionCookie, getSession } from '@/lib/auth/session'
import { accountDeactivateResultSchema } from '@/features/auth/account-security/schemas/account-security.schema'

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
  const rawBody = await request.text().catch(() => '')
  if (rawBody.trim().length > 0) {
    return errorResponse(
      400,
      'INVALID_BODY',
      'Account deactivation takes no request body',
      requestId,
    )
  }
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const result = await backendFetch<unknown>('/api/v1/auth/account/deactivate', {
      method: 'POST',
      backendToken: session.token,
      headers: { 'Idempotency-Key': idempotencyKey },
    })
    const data = accountDeactivateResultSchema.safeParse(result.data)
    if (!data.success) {
      throw new RouteError(502, 'UPSTREAM_INVALID_RESPONSE', 'Deactivation response was invalid')
    }
    await clearSessionCookie()
    return jsonResponse(
      {
        data: { status: data.data.status, retention_days: data.data.retention_days },
        request_id: result.requestId ?? requestId,
      },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
