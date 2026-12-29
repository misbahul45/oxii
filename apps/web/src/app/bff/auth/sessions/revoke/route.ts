import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { RouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import {
  sessionRevokeBodySchema,
  sessionRevokeResultSchema,
} from '@/features/auth/account-security/schemas/account-security.schema'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: sessionRevokeBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>('/api/v1/auth/sessions/revoke', {
        method: 'POST',
        body,
        backendToken: session.token,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      const data = sessionRevokeResultSchema.safeParse(result.data)
      if (!data.success) {
        throw new RouteError(
          502,
          'UPSTREAM_INVALID_RESPONSE',
          'Session revoke response was invalid',
        )
      }
      return jsonResponse(
        {
          data: { session_id: data.data.session_id, revoked: true },
          request_id: result.requestId ?? requestId,
        },
        200,
        requestId,
      )
    },
  })
}
