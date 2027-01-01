import { quotaOverviewSchema } from '@/features/billing/billing'
import { billingRequest } from '@/features/billing/billing-server'
import { getRequestId } from '@/lib/api/http'

export async function GET(request: Request) {
  return billingRequest(getRequestId(request), '/quota', quotaOverviewSchema)
}
