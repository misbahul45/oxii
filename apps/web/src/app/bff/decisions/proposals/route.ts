import { proposalListSchema } from '@/features/decisions/schemas/decisions.schema'
import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { z } from 'zod'

const querySchema = z.object({
  workspace_slug: z.string().min(1).max(100),
})

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const parsed = parseSearchParams(request, querySchema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    const params = new URLSearchParams({ workspace_slug: parsed.data.workspace_slug })
    const result = await backendFetch<unknown>(`/api/v1/decisions/proposals?${params.toString()}`, {
      backendToken: session.token,
    })
    const proposals = proposalListSchema.safeParse(result.data)
    if (!proposals.success)
      return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Invalid proposals', requestId)
    return jsonResponse(
      { data: proposals.data, request_id: result.requestId ?? requestId },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
