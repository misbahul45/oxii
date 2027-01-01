import {
  checkoutRequestSchema,
  checkoutResultSchema,
  invoicesListSchema,
} from '@/features/billing/billing'
import { paymentsRequest } from '@/features/billing/billing-server'
import { getRequestId } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'

export async function GET(request: Request) {
  return paymentsRequest(getRequestId(request), '/invoices', invoicesListSchema)
}

export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: checkoutRequestSchema,
    execute: ({ requestId, idempotencyKey, body }) =>
      paymentsRequest(requestId, '/checkout', checkoutResultSchema, {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': idempotencyKey },
      }),
  })
}
