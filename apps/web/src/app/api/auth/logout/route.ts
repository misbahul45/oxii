import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { clearSessionCookie } from '@/lib/auth/session'

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }
  await clearSessionCookie()
  return jsonResponse({ data: { logged_out: true }, request_id: requestId }, 200, requestId)
}
