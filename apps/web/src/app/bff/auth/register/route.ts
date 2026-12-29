import { backendFetch } from '@/lib/api/backend'
import { jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { RouteError } from '@/lib/api/route-error'
import { pendingVerificationDataSchema, registrationBodySchema } from '@/lib/api/schemas'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: registrationBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const result = await backendFetch<unknown>('/api/v1/authentication/requests', {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      const status = pendingVerificationDataSchema.safeParse(result.data)
      if (!status.success) {
        throw new RouteError(
          502,
          'UPSTREAM_INVALID_RESPONSE',
          'Registration did not report a pending verification account',
        )
      }
      return jsonResponse(
        { data: { status: status.data.status }, request_id: result.requestId ?? requestId },
        202,
        requestId,
      )
    },
  })
}
