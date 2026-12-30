import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import {
  knowledgeVersionIdSchema,
  knowledgeVersionQuerySchema,
} from '@/features/knowledge/schemas/knowledge.schema'

export async function GET(
  request: Request,
  context: { params: Promise<{ versionId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { versionId } = await context.params
  const idResult = knowledgeVersionIdSchema.safeParse(versionId)
  if (!idResult.success) {
    return errorResponse(400, 'INVALID_VERSION_ID', 'Version id must be a valid UUID', requestId)
  }
  const parsed = parseSearchParams(request, knowledgeVersionQuerySchema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    const params = new URLSearchParams({ workspace_slug: parsed.data.workspace_slug })
    const result = await backendFetch<unknown>(
      `/api/v1/knowledge/versions/${encodeURIComponent(idResult.data)}?${params.toString()}`,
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
