import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import {
  importIdSchema,
  importQuerySchema,
} from '@/features/import-sync/schemas/import-sync.schema'

export async function GET(
  request: Request,
  context: { params: Promise<{ importId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const parsed = parseSearchParams(request, importQuerySchema, requestId)
  if (!parsed.ok) return parsed.response
  const { importId } = await context.params
  const idResult = importIdSchema.safeParse(importId)
  if (!idResult.success) {
    return errorResponse(400, 'INVALID_IMPORT_ID', 'Import ID tidak valid', requestId)
  }
  try {
    const params = new URLSearchParams({ workspace_slug: parsed.data.workspace_slug })
    const result = await backendFetch<unknown>(
      `/api/v1/import-sync/requests/${encodeURIComponent(idResult.data)}?${params.toString()}`,
      {
        backendToken: session.token,
        headers: { 'x-request-id': requestId },
      },
    )
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      result.status,
      result.requestId ?? requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
