import { currentSubscriptionSchema } from '@/features/billing/subscription'
import { subscriptionsRequest } from '@/features/billing/subscription-server'
import { getRequestId } from '@/lib/api/http'

export async function GET(request: Request) {
  return subscriptionsRequest(getRequestId(request), '/current', currentSubscriptionSchema)
}
