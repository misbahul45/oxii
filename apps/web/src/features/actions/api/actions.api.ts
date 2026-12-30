import { bffRequest } from '@/lib/api/bff-client'

import {
  actionCancelBodySchema,
  actionCancelResultSchema,
  actionProposalResultSchema,
  actionProposeBodySchema,
  type ActionCancelBody,
  type ActionCancelResult,
  type ActionProposalResult,
  type ActionProposeBody,
} from '../schemas/actions.schema'

export async function proposePriceChange(
  body: ActionProposeBody,
  idempotencyKey: string,
): Promise<ActionProposalResult> {
  const payload = actionProposeBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/action-center/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return actionProposalResultSchema.parse(data)
}

export async function cancelAction(
  actionId: string,
  body: ActionCancelBody,
  idempotencyKey: string,
): Promise<ActionCancelResult> {
  const payload = actionCancelBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/actions/${encodeURIComponent(actionId)}/cancel`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return actionCancelResultSchema.parse(data)
}
