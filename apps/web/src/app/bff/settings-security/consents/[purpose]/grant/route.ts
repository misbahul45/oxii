import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import {
  grantConsentBodySchema,
  PURPOSE_PARAM_PATTERN,
} from '@/features/settings-security/schemas/settings-security.schema'

export async function POST(
  request: Request,
  context: { params: Promise<{ purpose: string }> },
): Promise<Response> {
  const { purpose } = await context.params
  if (!PURPOSE_PARAM_PATTERN.test(purpose)) {
    return errorResponse(
      400,
      'VALIDATION_ERROR',
      'Invalid processing purpose parameter',
      getRequestId(request),
    )
  }
  return handleIdempotentMutation({
    request,
    schema: grantConsentBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/settings-security/consents/${encodeURIComponent(purpose)}/grant`,
        {
          method: 'POST',
          body,
          backendToken: session.token,
          headers: {
            'Idempotency-Key': idempotencyKey,
            'x-request-id': requestId,
          },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        result.status,
        result.requestId ?? requestId,
      )
    },
  })
}
