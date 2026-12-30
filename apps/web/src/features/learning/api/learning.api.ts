import { bffRequest } from '@/lib/api/bff-client'

import {
  learningDraftBodySchema,
  learningHypothesisSchema,
  learningReviewBodySchema,
  learningReviewResultSchema,
  type LearningDraftBody,
  type LearningHypothesis,
  type LearningReviewBody,
  type LearningReviewResult,
} from '../schemas/learning.schema'

export async function draftHypothesis(
  body: LearningDraftBody,
  idempotencyKey: string,
): Promise<LearningHypothesis> {
  const payload = learningDraftBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/learning/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return learningHypothesisSchema.parse(data)
}

export async function reviewHypothesis(
  hypothesisId: string,
  body: LearningReviewBody,
  idempotencyKey: string,
): Promise<LearningReviewResult> {
  const payload = learningReviewBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/learning/hypotheses/${encodeURIComponent(hypothesisId)}/review`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return learningReviewResultSchema.parse(data)
}
