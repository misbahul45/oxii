import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { approvalListQuerySchema } from '@/features/approval/schemas/approval.schema'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const parsed = parseSearchParams(request, approvalListQuerySchema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    const params = new URLSearchParams({
      limit: String(parsed.data.limit),
      offset: String(parsed.data.offset),
    })
    if (parsed.data.status) params.set('status', parsed.data.status)
    const result = await backendFetch<unknown>(`/api/v1/approval?${params.toString()}`, {
      backendToken: session.token,
      headers: { 'x-request-id': requestId },
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      200,
      result.requestId ?? requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
