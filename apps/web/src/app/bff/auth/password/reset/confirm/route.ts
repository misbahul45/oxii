import { backendFetch } from '@/lib/api/backend'
import { jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { RouteError } from '@/lib/api/route-error'
import { passwordResetConfirmBodySchema, passwordResetConfirmDataSchema } from '@/lib/api/schemas'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: passwordResetConfirmBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const result = await backendFetch<unknown>('/api/v1/auth/password/reset/confirm', {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      const status = passwordResetConfirmDataSchema.safeParse(result.data)
      if (!status.success) {
        throw new RouteError(502, 'UPSTREAM_INVALID_RESPONSE', 'Password reset was not confirmed')
      }
      return jsonResponse(
        { data: { status: status.data.status }, request_id: result.requestId ?? requestId },
        200,
        requestId,
      )
    },
  })
}
