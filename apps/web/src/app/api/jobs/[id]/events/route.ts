import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { jobIdSchema } from '@/lib/api/schemas'
import { getSession } from '@/lib/auth/session'
import type { JobEventsData } from '@/lib/types/api'

export async function GET(
  request: Request,
  context: { params: Promise<{ id: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { id } = await context.params
  const idResult = jobIdSchema.safeParse(id)
  if (!idResult.success) {
    return errorResponse(400, 'INVALID_JOB_ID', 'Job id must be a valid UUID', requestId)
  }
  try {
    const result = await backendFetch<JobEventsData>(
      `/api/v1/jobs/${encodeURIComponent(idResult.data)}/events`,
      { backendToken: session.token },
    )
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
