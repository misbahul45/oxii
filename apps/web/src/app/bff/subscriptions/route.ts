import { subscriptionResultSchema, trialRequestSchema } from '@/features/billing/subscription'
import { subscriptionsRequest } from '@/features/billing/subscription-server'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'

export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: trialRequestSchema,
    execute: ({ requestId, idempotencyKey, body }) =>
      subscriptionsRequest(requestId, '', subscriptionResultSchema, {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      }),
  })
}
