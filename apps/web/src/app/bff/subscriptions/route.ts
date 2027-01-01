import {
  overviewSchema,
  subscriptionCommandSchema,
  subscriptionResultSchema,
  trialRequestSchema,
} from '@/features/billing/subscription'
import { getRequestId } from '@/lib/api/http'
import { subscriptionsRequest } from '@/features/billing/subscription-server'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'

export async function GET(request: Request) {
  return subscriptionsRequest(getRequestId(request), '', overviewSchema)
}

export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: subscriptionCommandSchema.or(trialRequestSchema),
    execute: ({ requestId, idempotencyKey, body }) =>
      subscriptionsRequest(requestId, '', subscriptionResultSchema, {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      }),
  })
}
