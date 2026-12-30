import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const learningDraftBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    outcome_id: z.uuid('ID hasil evaluasi tidak valid'),
    expected_version: z.number().int().min(1, 'Versi sumber yang diharapkan minimal 1'),
    text: z.string().trim().min(1, 'Teks hipotesis wajib diisi').max(2000),
  })
  .strict()

export const learningHypothesisSchema = z.object({
  hypothesis_id: z.uuid(),
  outcome_id: z.uuid(),
  source_version: z.number().int().min(1),
  author_id: z.uuid(),
  text: z.string().min(1),
  status: z.string().min(1),
  policy_version: z.string().min(1),
})

export const learningReviewBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    decision: z.enum(['accept', 'reject']),
  })
  .strict()

export const learningReviewResultSchema = learningHypothesisSchema.extend({
  reviewer_id: z.uuid(),
  decision: z.enum(['accept', 'reject']),
  reviewed_at: z.string().min(1),
})

export type LearningDraftBody = z.infer<typeof learningDraftBodySchema>
export type LearningHypothesis = z.infer<typeof learningHypothesisSchema>
export type LearningReviewBody = z.infer<typeof learningReviewBodySchema>
export type LearningReviewResult = z.infer<typeof learningReviewResultSchema>
