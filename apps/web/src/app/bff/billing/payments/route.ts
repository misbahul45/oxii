import { paymentsListSchema } from '@/features/billing/billing'
import { paymentsRequest } from '@/features/billing/billing-server'
import { getRequestId } from '@/lib/api/http'

export async function GET(request: Request) {
  return paymentsRequest(getRequestId(request), '', paymentsListSchema)
}
