import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { normalizeAgents } from '@/lib/api/health-normalize'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const result = await backendFetch<unknown>('/api/v1/agents', {
      backendToken: session.token,
    })
    return jsonResponse(
      {
        data: { items: normalizeAgents(result.data) },
        request_id: result.requestId ?? requestId,
      },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
