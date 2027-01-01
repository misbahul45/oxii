import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { teamTokenBodySchema } from '@/features/team/schemas/team.schema'

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  return handleIdempotentMutation({
    request,
    schema: teamTokenBodySchema,
    execute: async ({ body, idempotencyKey, requestId: reqId }) => {
      const result = await backendFetch<unknown>('/api/v1/team/invitations/accept', {
        method: 'POST',
        body,
        backendToken: session.token,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      return jsonResponse({ data: result.data, request_id: result.requestId ?? reqId }, 200, reqId)
    },
  })
}
