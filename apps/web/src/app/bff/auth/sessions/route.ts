import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError, RouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { sessionListResultSchema } from '@/features/auth/account-security/schemas/account-security.schema'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }

  try {
    const result = await backendFetch<unknown>('/api/v1/auth/sessions', {
      backendToken: session.token,
    })
    const parsed = sessionListResultSchema.safeParse(result.data)
    if (!parsed.success) {
      throw new RouteError(502, 'UPSTREAM_INVALID_RESPONSE', 'Session list response was invalid')
    }
    return jsonResponse(
      {
        data: { sessions: parsed.data.sessions },
        request_id: result.requestId ?? requestId,
      },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
