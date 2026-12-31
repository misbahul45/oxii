import { z } from 'zod'
import { historySchema } from '@/features/billing/plans'
import { plansRequest } from '@/features/billing/plans-server'
import { errorResponse, getRequestId } from '@/lib/api/http'

export async function GET(request: Request, context: { params: Promise<{ planId: string }> }) {
  const requestId = getRequestId(request)
  const { planId } = await context.params
  const before = new URL(request.url).searchParams.get('before_version')
  if (!z.uuid().safeParse(planId).success || (before !== null && !/^[1-9]\d{0,9}$/.test(before))) {
    return errorResponse(400, 'INVALID_REQUEST', 'Invalid plan or version', requestId)
  }
  const cursor = before ? `?before_version=${before}` : ''
  return plansRequest(requestId, `/${planId}/versions${cursor}`, historySchema)
}
