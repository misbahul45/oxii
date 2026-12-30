'use client'

import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'

import { draftHypothesis, reviewHypothesis } from '../api/learning.api'
import type { LearningDraftBody, LearningReviewBody } from '../schemas/learning.schema'

export function useDraftHypothesis() {
  return useMutation({
    mutationFn: (input: { body: LearningDraftBody; idempotencyKey?: string }) =>
      draftHypothesis(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Hipotesis berhasil dibuat.'),
  })
}

export function useReviewHypothesis() {
  return useMutation({
    mutationFn: (input: {
      hypothesisId: string
      body: LearningReviewBody
      idempotencyKey?: string
    }) =>
      reviewHypothesis(input.hypothesisId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Hipotesis berhasil ditinjau.'),
  })
}
