import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const decisionApproveBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    action_id: z.uuid('ID usulan tidak valid'),
    expected_version: z.number().int().min(1, 'Versi usulan minimal 1'),
    reviewed_sha256: z.string().regex(/^[a-f0-9]{64}$/),
    decision: z.enum(['approved', 'rejected']),
    rejection_reason: z.string().trim().min(1, 'Tuliskan alasan penolakan.').max(1000).optional(),
    reauth_token: z.string().trim().min(1).max(512).optional(),
  })
  .strict()
  .refine((data) => (data.decision === 'rejected') === Boolean(data.rejection_reason), {
    message: 'Alasan penolakan hanya wajib untuk usulan yang ditolak.',
  })

export const decisionApproveResultSchema = z.object({
  decision_id: z.uuid(),
  action_id: z.uuid(),
  status: z.enum(['approved', 'rejected']),
  proposal_version: z.number().int().min(1),
  policy_version: z.string().min(1),
  high_risk: z.boolean(),
  reauthenticated: z.boolean(),
  approver_id: z.uuid(),
  expires_at: z.string().min(1),
})

export const decisionReauthBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    password: z.string().min(1, 'Kata sandi wajib diisi').max(256),
  })
  .strict()

export const decisionReauthResultSchema = z.object({
  reauth_token: z.string().min(1),
  reauth_token_id: z.uuid(),
  purpose: z.literal('reauth'),
  expires_at: z.string().min(1),
})

export const decisionRevisionBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    expected_version: z.number().int().min(1, 'Versi usulan minimal 1'),
    reason: z
      .string()
      .trim()
      .min(1, 'Alasan revisi wajib diisi')
      .max(2000, 'Maksimal 2000 karakter'),
  })
  .strict()

export const decisionRevisionResultSchema = z.object({
  decision_id: z.uuid(),
  action_id: z.uuid(),
  status: z.literal('revision'),
  version: z.number().int().min(1),
  source_version: z.number().int().min(1).nullable(),
  actor_id: z.uuid().nullable(),
  reason: z.string().nullable(),
  recorded_at: z.string().nullable(),
})

export const policySetBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    threshold: z
      .number()
      .int('Ambang harus bilangan bulat')
      .min(0, 'Ambang tidak boleh negatif')
      .max(Number.MAX_SAFE_INTEGER, 'Ambang terlalu besar'),
    expected_version: z.number().int().min(0),
  })
  .strict()

export const policyRecordSchema = z.object({
  status: z.string().min(1),
  version: z.number().int().min(1),
  threshold: z.number().int().min(0),
  revision_id: z.uuid().optional(),
  approved_by: z.string().optional(),
  approved_at: z.string().optional(),
})

export const policyRevisionSchema = policyRecordSchema.extend({
  revision_id: z.uuid(),
  tenant_id: z.string().optional(),
})

export const policyActivateBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    expected_version: z.number().int().min(1),
  })
  .strict()

export const policyListSchema = z.object({
  active: policyRecordSchema.nullable(),
  revisions: z.array(policyRevisionSchema),
})

export const proposalListItemSchema = z.object({
  id: z.uuid(),
  is_proposer: z.boolean(),
  high_risk: z.boolean(),
  payload_sha256: z
    .string()
    .regex(/^[a-f0-9]{64}$/)
    .optional(),
  original_amount: z.number().optional(),
  status: z.string().min(1),
  version: z.number().int().min(1),
  kind: z.string().optional(),
  product_id: z.string().optional(),
  amount: z.number().optional(),
  reason: z.string().optional(),
  proposer_id: z.string().optional(),
  policy_version: z.string().optional(),
  created_at: z.string().optional(),
  revision_reason: z.string().nullable().optional(),
  rejection_reason: z.string().nullable().optional(),
  source_version: z.number().nullable().optional(),
  revision_at: z.string().nullable().optional(),
})

export const proposalListSchema = z.object({
  items: z.array(proposalListItemSchema),
  decisions: z.array(
    z.object({ decision: z.string(), proposal_id: z.uuid(), proposal_version: z.number().int() }),
  ),
})

export type DecisionApproveBody = z.infer<typeof decisionApproveBodySchema>
export type DecisionApproveResult = z.infer<typeof decisionApproveResultSchema>
export type DecisionReauthBody = z.infer<typeof decisionReauthBodySchema>
export type DecisionReauthResult = z.infer<typeof decisionReauthResultSchema>
export type DecisionRevisionBody = z.infer<typeof decisionRevisionBodySchema>
export type DecisionRevisionResult = z.infer<typeof decisionRevisionResultSchema>
export type PolicySetBody = z.infer<typeof policySetBodySchema>
export type PolicyRecord = z.infer<typeof policyRecordSchema>
export type PolicyRevision = z.infer<typeof policyRevisionSchema>
export type PolicyActivateBody = z.infer<typeof policyActivateBodySchema>
export type PolicyList = z.infer<typeof policyListSchema>
export type ProposalListItem = z.infer<typeof proposalListItemSchema>
export type ProposalList = z.infer<typeof proposalListSchema>
