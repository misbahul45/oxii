import { getRequestId, jsonResponse, errorResponse } from '@/lib/api/http'
import { getSession } from '@/lib/auth/session'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  return jsonResponse(
    {
      data: {
        user: {
          id: session.sub,
          tenant_id: session.tenant_id,
          email: session.email,
          role: session.role,
        },
      },
      request_id: requestId,
    },
    200,
    requestId,
  )
}
