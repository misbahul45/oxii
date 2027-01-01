import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { clearSessionCookie, getSession } from '@/lib/auth/session'

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }
  const session = await getSession()
  await clearSessionCookie()
  if (!session) {
    return jsonResponse({ data: { logged_out: true }, request_id: requestId }, 200, requestId)
  }
  try {
    await backendFetch<unknown>('/api/v1/auth/logout', {
      method: 'POST',
      backendToken: session.token,
      headers: { 'x-request-id': requestId },
    })
  } catch {
    return jsonResponse({ data: { logged_out: true }, request_id: requestId }, 200, requestId)
  }
  return jsonResponse({ data: { logged_out: true }, request_id: requestId }, 200, requestId)
}
