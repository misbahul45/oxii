import { bffRequest } from '@/lib/api/bff-client'

import {
  signalAcknowledgeBodySchema,
  signalAcknowledgeResultSchema,
  signalResultSchema,
  signalReviewBodySchema,
  type SignalAcknowledgeBody,
  type SignalAcknowledgeResult,
  type SignalResult,
  type SignalReviewBody,
} from '../schemas/signals.schema'

export async function reviewSignal(
  body: SignalReviewBody,
  idempotencyKey: string,
): Promise<SignalResult> {
  const payload = signalReviewBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/proactive-intelligence/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return signalResultSchema.parse(data)
}

export async function acknowledgeSignal(
  alertId: string,
  body: SignalAcknowledgeBody,
  idempotencyKey: string,
): Promise<SignalAcknowledgeResult> {
  const payload = signalAcknowledgeBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/alerts/${encodeURIComponent(alertId)}/acknowledge`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return signalAcknowledgeResultSchema.parse(data)
}
