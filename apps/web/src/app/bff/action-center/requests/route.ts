import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { actionProposeBodySchema } from '@/features/actions/schemas/actions.schema'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: actionProposeBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>('/api/v1/action-center/requests', {
        method: 'POST',
        body,
        backendToken: session.token,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        result.status,
        requestId,
      )
    },
  })
}
