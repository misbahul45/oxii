import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { revokeAiConsentBodySchema } from '@/features/settings-security/schemas/settings-security.schema'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: revokeAiConsentBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>('/api/v1/settings/consent/revoke', {
        method: 'POST',
        body,
        backendToken: session.token,
        headers: {
          'Idempotency-Key': idempotencyKey,
          'x-request-id': requestId,
        },
      })
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        result.status,
        result.requestId ?? requestId,
      )
    },
  })
}
