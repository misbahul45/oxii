import { z } from 'zod'

import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { activatePolicyRevisionSchema } from '@/features/automation-policy/schemas/policy.schema'

const policyIdParamSchema = z.string().uuid()

export async function POST(
  request: Request,
  context: { params: Promise<{ policyId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { policyId } = await context.params
  const parsedId = policyIdParamSchema.safeParse(policyId)
  if (!parsedId.success) {
    return errorResponse(400, 'VALIDATION_ERROR', 'Invalid policy ID format', requestId)
  }
  return handleIdempotentMutation({
    request,
    schema: activatePolicyRevisionSchema,
    execute: async ({ body, idempotencyKey, requestId: mutationRequestId }) => {
      const result = await backendFetch<unknown>(
        `/api/v1/automation/policies/${encodeURIComponent(parsedId.data)}/activate`,
        {
          method: 'POST',
          backendToken: session.token,
          body,
          headers: {
            'Idempotency-Key': idempotencyKey,
            'x-request-id': mutationRequestId,
          },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? mutationRequestId },
        200,
        result.requestId ?? mutationRequestId,
      )
    },
  })
}
