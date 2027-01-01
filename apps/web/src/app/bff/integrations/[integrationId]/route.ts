import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import {
  integrationIdSchema,
  integrationQuerySchema,
} from '@/features/integrations/schemas/integrations.schema'

export async function GET(
  request: Request,
  context: { params: Promise<{ integrationId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const parsed = parseSearchParams(request, integrationQuerySchema, requestId)
  if (!parsed.ok) return parsed.response
  const { integrationId } = await context.params
  const idResult = integrationIdSchema.safeParse(integrationId)
  if (!idResult.success) {
    return errorResponse(400, 'INVALID_INTEGRATION_ID', 'Integration ID tidak valid', requestId)
  }
  try {
    const params = new URLSearchParams({ workspace_slug: parsed.data.workspace_slug })
    const result = await backendFetch<unknown>(
      `/api/v1/integrations/${encodeURIComponent(idResult.data)}?${params.toString()}`,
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
