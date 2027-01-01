import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

const REQUEST_ID_PARAM = /^[A-Za-z0-9_-]{8,128}$/

export async function GET(
  request: Request,
  context: { params: Promise<{ requestId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { requestId: lookupId } = await context.params
  if (!REQUEST_ID_PARAM.test(lookupId)) {
    return errorResponse(400, 'VALIDATION_ERROR', 'Invalid request ID format', requestId)
  }
  try {
    const result = await backendFetch<unknown>(
      `/api/v1/automation-policy/requests/${encodeURIComponent(lookupId)}`,
      {
        backendToken: session.token,
        headers: { 'x-request-id': requestId },
      },
    )
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      200,
      result.requestId ?? requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
