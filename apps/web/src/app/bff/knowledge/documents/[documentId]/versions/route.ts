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
  { params }: { params: Promise<{ documentId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { documentId } = await params
  const parsedId = knowledgeVersionIdSchema.safeParse(documentId)
  if (!parsedId.success) {
    return errorResponse(400, 'VALIDATION_ERROR', 'Invalid document id', requestId)
  }
  const parsed = parseSearchParams(request, knowledgeVersionQuerySchema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    const search = new URLSearchParams({ workspace_slug: parsed.data.workspace_slug })
    const result = await backendFetch<unknown>(
      `/api/v1/knowledge/documents/${encodeURIComponent(parsedId.data)}/versions?${search.toString()}`,
      {
        backendToken: session.token,
      },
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
