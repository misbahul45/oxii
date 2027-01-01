import { limitDecisionSchema, limitRequestSchema } from '@/features/billing/billing'
import { billingRequest } from '@/features/billing/billing-server'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'

export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: limitRequestSchema,
    execute: ({ requestId, idempotencyKey, body }) =>
      billingRequest(requestId, '/limits', limitDecisionSchema, {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      }),
  })
}
