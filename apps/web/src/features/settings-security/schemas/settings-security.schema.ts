import { z } from 'zod'

export const CONSENT_PURPOSES = [
  'optional_analytics',
  'optional_product_telemetry',
  'optional_marketing_insights',
  'optional_ai_processing',
  'optional_ai_training',
] as const

export const PURPOSE_PARAM_PATTERN = /^[a-z0-9_]{3,64}$/
export const REQUEST_ID_PARAM_PATTERN = /^[A-Za-z0-9_-]{8,128}$/

export const consentDecisionSchema = z.enum(['granted', 'revoked'])
export const consentCategorySchema = z.enum(['optional_processing', 'optional_ai'])

export const revokeConsentBodySchema = z
  .object({
    purpose: z.string().trim().min(1).max(64),
    expected_version: z.number().int().min(1),
    policy_version: z.string().trim().min(1).max(32).default('2026-01'),
    reason: z.string().trim().max(500).nullable().optional(),
  })
  .strict()

export const revokeAiConsentBodySchema = z
  .object({
    purpose: z.string().trim().min(1).max(64).default('optional_ai_processing'),
    expected_version: z.number().int().min(1),
    policy_version: z.string().trim().min(1).max(32).default('2026-01'),
    reason: z.string().trim().max(500).nullable().optional(),
  })
  .strict()

export const grantConsentBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
    policy_version: z.string().trim().min(1).max(32).default('2026-01'),
    reason: z.string().trim().max(500).nullable().optional(),
  })
  .strict()

export const consentItemSchema = z.object({
  tenant_id: z.string().uuid(),
  consent_id: z.string().uuid().nullable(),
  purpose: z.string(),
  label: z.string(),
  description: z.string(),
  consequence: z.string(),
  category: consentCategorySchema,
  policy_version: z.string(),
  decision: consentDecisionSchema,
  version: z.number().int().min(1),
  decided_at: z.string().nullable(),
  withdrawn_at: z.string().nullable(),
})

export const consentHistoryItemSchema = z.object({
  consent_id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  user_id: z.string().uuid(),
  purpose: z.string(),
  purpose_label: z.string(),
  policy_version: z.string(),
  decision: consentDecisionSchema,
  version: z.number().int().min(1),
  reason: z.string().nullable(),
  event_name: z.string(),
  correlation_id: z.string(),
  decided_at: z.string(),
  withdrawn_at: z.string().nullable(),
})

export const consentOverviewSchema = z.object({
  tenant_id: z.string().uuid(),
  actor_role: z.string(),
  can_manage_consent: z.boolean(),
  policy_version: z.string(),
  items: z.array(consentItemSchema),
  history: z.array(consentHistoryItemSchema),
})

export const consentMutationSchema = z.object({
  consent_id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  purpose: z.string(),
  decision: consentDecisionSchema,
  policy_version: z.string(),
  version: z.number().int().min(1),
  event_name: z.string(),
  correlation_id: z.string(),
  decided_at: z.string(),
  withdrawn_at: z.string().nullable(),
  replayed: z.boolean().default(false),
})

export const consentEnforcementSchema = z.object({
  tenant_id: z.string().uuid(),
  purpose: z.string(),
  decision: consentDecisionSchema,
  allowed: z.boolean(),
  policy_version: z.string(),
  version: z.number().int().min(1),
  withdrawn_at: z.string().nullable(),
})

export const consentLookupSchema = z.object({
  found: z.boolean(),
  record: consentHistoryItemSchema.nullable(),
})

export type ConsentItem = z.infer<typeof consentItemSchema>
export type ConsentHistoryItem = z.infer<typeof consentHistoryItemSchema>
export type ConsentOverview = z.infer<typeof consentOverviewSchema>
export type ConsentMutation = z.infer<typeof consentMutationSchema>
export type ConsentEnforcement = z.infer<typeof consentEnforcementSchema>
export type ConsentLookup = z.infer<typeof consentLookupSchema>
export type RevokeConsentBody = z.infer<typeof revokeConsentBodySchema>
export type RevokeAiConsentBody = z.infer<typeof revokeAiConsentBodySchema>
export type GrantConsentBody = z.infer<typeof grantConsentBodySchema>
