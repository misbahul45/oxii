import { catalogSchema, changeSchema, revisionSchema } from '@/features/billing/plans'
import { plansRequest } from '@/features/billing/plans-server'
import { getRequestId } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'

export async function GET(request: Request) {
  return plansRequest(getRequestId(request), '', catalogSchema)
}

export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: changeSchema,
    execute: ({ requestId, idempotencyKey, body }) =>
      plansRequest(requestId, '', revisionSchema, {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      }),
  })
}
