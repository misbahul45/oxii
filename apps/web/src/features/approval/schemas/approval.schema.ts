import { z } from 'zod'

export const approvalStatusSchema = z.enum([
  'pending',
  'approved',
  'rejected',
  'revision_requested',
  'canceled',
  'expired',
])
export const approvalDecisionValueSchema = z.enum([
  'approved',
  'rejected',
  'revision_requested',
  'canceled',
])
export const riskLevelSchema = z.enum(['low', 'medium', 'high', 'critical'])
export const approvalCurrencySchema = z.enum(['IDR', 'USD'])

export const approvalListQuerySchema = z.object({
  status: approvalStatusSchema.or(z.literal('all')).optional(),
  limit: z.coerce.number().int().min(1).max(100).default(20),
  offset: z.coerce.number().int().min(0).default(0),
})

export const decideApprovalSchema = z
  .object({
    approval_id: z.string().uuid('ID usulan tidak valid'),
    decision: z.enum(['approved', 'rejected']),
    expected_version: z.coerce.number().int().min(1),
    payload_version: z.coerce.number().int().min(1),
    payload_hash: z.string().length(64, 'Hash integritas payload tidak valid'),
    policy_version: z.string().trim().min(1).max(64),
    reason: z.string().trim().max(500).optional(),
  })
  .strict()

export const requestRevisionSchema = z
  .object({
    expected_version: z.coerce.number().int().min(1),
    payload_version: z.coerce.number().int().min(1),
    payload_hash: z.string().length(64, 'Hash integritas payload tidak valid'),
    reason: z.string().trim().min(3, 'Alasan revisi minimal 3 karakter').max(500),
  })
  .strict()

export const approvalRequestItemSchema = z.object({
  id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  action_type: z.string(),
  title: z.string(),
  summary: z.string(),
  risk_level: riskLevelSchema,
  estimated_cost_amount: z.union([z.number(), z.string()]),
  currency: approvalCurrencySchema,
  evidence: z.record(z.string(), z.unknown()),
  payload: z.record(z.string(), z.unknown()),
  payload_version: z.number().int().min(1),
  payload_hash: z.string(),
  policy_version: z.string(),
  status: approvalStatusSchema,
  version: z.number().int().min(1),
  proposed_by: z.string(),
  expires_at: z.string(),
  reauth_required: z.boolean(),
  last_decision_id: z.string().uuid().nullable(),
  last_reason: z.string().nullable(),
  created_at: z.string(),
  updated_at: z.string(),
})

export const approvalDecisionItemSchema = z.object({
  id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  approval_request_id: z.string().uuid(),
  decided_by_user_id: z.string().uuid().nullable(),
  decision: approvalDecisionValueSchema,
  payload_version: z.number().int().min(1),
  payload_hash: z.string(),
  policy_version: z.string(),
  request_version: z.number().int().min(1),
  reason: z.string().nullable(),
  reauthenticated_at: z.string().nullable(),
  event_name: z.string(),
  correlation_id: z.string(),
  outcome_status: z.string(),
  decided_at: z.string(),
  proposal_title: z.string().nullable().optional(),
  proposal_summary: z.string().nullable().optional(),
})

export const approvalListDataSchema = z.object({
  tenant_id: z.string().uuid(),
  items: z.array(approvalRequestItemSchema),
  recent_decisions: z.array(approvalDecisionItemSchema),
  total: z.number().int().min(0),
  pending_count: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const approvalMutationDataSchema = z.object({
  request: approvalRequestItemSchema,
  decision: approvalDecisionItemSchema,
  status: approvalStatusSchema,
  event_name: z.string(),
  correlation_id: z.string(),
  replayed: z.boolean().default(false),
})

export const approvalLookupDataSchema = z.object({
  found: z.boolean(),
  decision: approvalDecisionItemSchema.nullable(),
})

export type ApprovalStatus = z.infer<typeof approvalStatusSchema>
export type RiskLevel = z.infer<typeof riskLevelSchema>
export type ApprovalRequestItem = z.infer<typeof approvalRequestItemSchema>
export type ApprovalDecisionItem = z.infer<typeof approvalDecisionItemSchema>
export type ApprovalListData = z.infer<typeof approvalListDataSchema>
export type ApprovalMutationData = z.infer<typeof approvalMutationDataSchema>
export type DecideApprovalInput = z.infer<typeof decideApprovalSchema>
export type RequestRevisionPayload = z.infer<typeof requestRevisionSchema>
