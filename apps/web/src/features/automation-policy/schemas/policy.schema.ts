import { z } from 'zod'

export const policyStatusSchema = z.enum(['draft', 'active', 'superseded', 'paused'])
export const policyCurrencySchema = z.enum(['IDR', 'USD'])

const strictFiniteNumber = (schema: z.ZodNumber) =>
  z.preprocess((value) => {
    if (typeof value === 'string') {
      const trimmed = value.trim()
      if (trimmed === '') return Number.NaN
      return Number(trimmed)
    }
    if (typeof value === 'number') return value
    return Number.NaN
  }, schema)

const strictOptionalDefaultNumber = (schema: z.ZodNumber, defaultValue: number) =>
  z.preprocess((value) => {
    if (value === undefined) return defaultValue
    if (typeof value === 'string') {
      const trimmed = value.trim()
      if (trimmed === '') return Number.NaN
      return Number(trimmed)
    }
    if (typeof value === 'number') return value
    return Number.NaN
  }, schema)

export const policyListQuerySchema = z.object({
  policy_key: z.string().trim().min(1).max(64).default('spending_approval_limit'),
  limit: z.coerce.number().int().min(1).max(100).default(20),
  offset: z.coerce.number().int().min(0).default(0),
})

export const createPolicyRequestSchema = z
  .object({
    policy_key: z
      .string()
      .trim()
      .min(1, 'Kunci kebijakan wajib diisi')
      .max(64, 'Kunci kebijakan maksimal 64 karakter')
      .default('spending_approval_limit'),
    name: z
      .string()
      .trim()
      .min(1, 'Nama kebijakan wajib diisi')
      .max(120, 'Nama kebijakan maksimal 120 karakter'),
    spending_limit_amount: strictFiniteNumber(
      z
        .number({ error: 'Batas pengeluaran wajib diisi dengan angka' })
        .finite('Batas pengeluaran harus berupa angka')
        .min(0, 'Batas pengeluaran tidak boleh negatif')
        .max(999_999_999_999.99, 'Batas pengeluaran melebihi batas maksimum'),
    ),
    requires_approval_above: strictFiniteNumber(
      z
        .number({ error: 'Ambang persetujuan wajib diisi dengan angka' })
        .finite('Ambang persetujuan harus berupa angka')
        .min(0, 'Ambang persetujuan tidak boleh negatif')
        .max(999_999_999_999.99, 'Ambang persetujuan melebihi batas maksimum'),
    ),
    currency: policyCurrencySchema.default('IDR'),
    max_actions_per_day: strictOptionalDefaultNumber(
      z
        .number({ error: 'Jumlah aksi per hari wajib diisi dengan angka' })
        .finite('Jumlah aksi per hari harus berupa angka')
        .int('Jumlah aksi harus bilangan bulat')
        .min(1, 'Minimal 1 aksi per hari')
        .max(10_000, 'Maksimal 10.000 aksi per hari'),
      20,
    ),
    emergency_stop: z.boolean().default(false),
    activate_immediately: z.boolean().default(true),
    expected_version: z.coerce
      .number({ error: 'Versi kebijakan harus berupa angka' })
      .int('Versi kebijakan harus bilangan bulat')
      .min(1, 'Versi kebijakan minimal 1')
      .optional(),
    reason: z.string().trim().max(500, 'Catatan maksimal 500 karakter').optional(),
  })
  .strict()
  .refine((value) => value.requires_approval_above <= value.spending_limit_amount, {
    message: 'Ambang persetujuan tidak boleh melebihi batas pengeluaran',
    path: ['requires_approval_above'],
  })

export const activatePolicyRevisionSchema = z
  .object({
    revision_id: z.string().uuid('ID revisi tidak valid'),
    expected_version: z.coerce
      .number({ error: 'Versi kebijakan harus berupa angka' })
      .int('Versi kebijakan harus bilangan bulat')
      .min(1, 'Versi kebijakan minimal 1'),
    reason: z.string().trim().max(500, 'Alasan aktivasi maksimal 500 karakter').optional(),
  })
  .strict()

export const policySummarySchema = z.object({
  id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  policy_key: z.string(),
  name: z.string(),
  active_version_id: z.string().uuid().nullable(),
  version: z.number().int().min(1),
  created_at: z.string(),
  updated_at: z.string(),
})

export const policyVersionSchema = z.object({
  id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  policy_id: z.string().uuid(),
  revision_number: z.number().int().min(1),
  status: policyStatusSchema,
  spending_limit_amount: z.union([z.number(), z.string()]),
  currency: policyCurrencySchema,
  requires_approval_above: z.union([z.number(), z.string()]),
  max_actions_per_day: z.number().int().min(1),
  emergency_stop: z.boolean(),
  reason: z.string().nullable(),
  event_name: z.string(),
  correlation_id: z.string(),
  activation_correlation_id: z.string().nullable().optional(),
  created_by_user_id: z.string().uuid().nullable(),
  activated_by_user_id: z.string().uuid().nullable(),
  activated_at: z.string().nullable(),
  superseded_at: z.string().nullable(),
  created_at: z.string(),
})

export const policyOverviewSchema = z.object({
  tenant_id: z.string().uuid(),
  actor_role: z.string(),
  can_manage_policy: z.boolean(),
  policy: policySummarySchema.nullable(),
  active_version: policyVersionSchema.nullable(),
  items: z.array(policyVersionSchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const policyMutationDataSchema = z.object({
  policy: policySummarySchema,
  revision: policyVersionSchema,
  previous_active_version_id: z.string().uuid().nullable(),
  event_name: z.string(),
  correlation_id: z.string(),
  replayed: z.boolean().default(false),
})

export const policyLookupDataSchema = z.object({
  found: z.boolean(),
  revision: policyVersionSchema.nullable(),
})

export type PolicyStatus = z.infer<typeof policyStatusSchema>
export type PolicyCurrency = z.infer<typeof policyCurrencySchema>
export type CreatePolicyInput = z.infer<typeof createPolicyRequestSchema>
export type ActivatePolicyRevisionInput = z.infer<typeof activatePolicyRevisionSchema>
export type PolicySummary = z.infer<typeof policySummarySchema>
export type PolicyVersion = z.infer<typeof policyVersionSchema>
export type PolicyOverview = z.infer<typeof policyOverviewSchema>
export type PolicyMutationResult = z.infer<typeof policyMutationDataSchema>
export type PolicyLookupResult = z.infer<typeof policyLookupDataSchema>
