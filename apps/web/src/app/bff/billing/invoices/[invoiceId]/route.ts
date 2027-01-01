import { z } from 'zod'
import { invoiceDetailSchema } from '@/features/billing/billing'
import { paymentsRequest } from '@/features/billing/billing-server'
import { errorResponse, getRequestId } from '@/lib/api/http'

export async function GET(request: Request, context: { params: Promise<{ invoiceId: string }> }) {
  const requestId = getRequestId(request)
  const { invoiceId } = await context.params
  if (!z.uuid().safeParse(invoiceId).success) {
    return errorResponse(400, 'INVALID_REQUEST', 'Invalid invoice id', requestId)
  }
  return paymentsRequest(requestId, `/invoices/${invoiceId}`, invoiceDetailSchema)
}
