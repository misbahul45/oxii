import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const executionStepSchema = z.object({
  step_id: z.uuid(),
  name: z.string().min(1),
  status: z.string().min(1),
  attempts: z.number().int().min(0),
  max_attempts: z.number().int().min(1),
  lease_until: z.string().nullable(),
})

export const executionExecuteBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    action_id: z.uuid('ID aksi tidak valid'),
  })
  .strict()

export const executionResultSchema = z.object({
  execution_id: z.uuid(),
  action_id: z.uuid(),
  status: z.string().min(1),
  decision_id: z.uuid(),
  policy_version: z.string().min(1),
  result: z.object({
    kind: z.string().min(1),
    product_id: z.uuid(),
    from_amount: z.number().int(),
    to_amount: z.number().int(),
    reason: z.string(),
  }),
  steps: z.array(executionStepSchema),
})

export const executionRetryBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
  })
  .strict()

export const executionRetryResultSchema = z.object({
  execution_id: z.uuid(),
  status: z.string().min(1),
  steps: z.array(executionStepSchema),
})

export type ExecutionStep = z.infer<typeof executionStepSchema>
export type ExecutionExecuteBody = z.infer<typeof executionExecuteBodySchema>
export type ExecutionResult = z.infer<typeof executionResultSchema>
export type ExecutionRetryBody = z.infer<typeof executionRetryBodySchema>
export type ExecutionRetryResult = z.infer<typeof executionRetryResultSchema>
