import { bffRequest } from '@/lib/api/bff-client'

import {
  copilotAnswerResultSchema,
  copilotAskBodySchema,
  type CopilotAnswerResult,
  type CopilotAskBody,
} from '../schemas/copilot.schema'

export async function askCopilot(
  body: CopilotAskBody,
  idempotencyKey: string,
): Promise<CopilotAnswerResult> {
  const payload = copilotAskBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/copilot', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return copilotAnswerResultSchema.parse(data)
}
