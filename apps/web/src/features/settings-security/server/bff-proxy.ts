import 'server-only'

import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

export async function proxyAuthenticatedGet(
  request: Request,
  backendPath: string,
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const result = await backendFetch<unknown>(backendPath, {
      backendToken: session.token,
      headers: { 'x-request-id': requestId },
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      result.status,
      result.requestId ?? requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
