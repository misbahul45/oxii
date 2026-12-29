import { backendFetch } from '@/lib/api/backend'
import { jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { RouteError } from '@/lib/api/route-error'
import { passwordResetRequestBodySchema, passwordResetRequestDataSchema } from '@/lib/api/schemas'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: passwordResetRequestBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const result = await backendFetch<unknown>('/api/v1/auth/password/reset', {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      const status = passwordResetRequestDataSchema.safeParse(result.data)
      if (!status.success) {
        throw new RouteError(
          502,
          'UPSTREAM_INVALID_RESPONSE',
          'Password reset request was not acknowledged',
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
