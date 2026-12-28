import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import type { JobSummaryData } from '@/lib/types/api'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const result = await backendFetch<JobSummaryData>('/api/v1/jobs/summary', {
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
