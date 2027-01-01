import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import {
  disconnectIntegrationBodySchema,
  integrationIdSchema,
} from '@/features/integrations/schemas/integrations.schema'

export async function POST(
  request: Request,
  context: { params: Promise<{ integrationId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { integrationId } = await context.params
  return handleIdempotentMutation({
    request,
    schema: disconnectIntegrationBodySchema,
    execute: async ({ body, idempotencyKey, requestId: reqId }) => {
      const idResult = integrationIdSchema.safeParse(integrationId)
      if (!idResult.success) {
        return errorResponse(400, 'INVALID_INTEGRATION_ID', 'Integration ID tidak valid', reqId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/integrations/${encodeURIComponent(idResult.data)}/disconnect`,
        {
          method: 'POST',
          body,
          backendToken: session.token,
          headers: {
            'Idempotency-Key': idempotencyKey,
            'x-request-id': reqId,
          },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? reqId },
        result.status,
        result.requestId ?? reqId,
      )
    },
  })
}
