import { z } from 'zod'

const price = z.strictObject({
  amount: z.string().regex(/^(0|[1-9]\d{0,11})$/),
  currency: z.literal('IDR'),
})
const moment = z.iso.datetime({ offset: true })

export const entitlementSchema = z.strictObject({
  feature_code: z.string().regex(/^\S+$/),
  metric_code: z.string().regex(/^\S+$/).nullable(),
  enabled: z.boolean(),
  quota_limit: z
    .string()
    .regex(/^[1-9]\d{0,11}$/)
    .nullable(),
  reset_policy: z.enum(['NEVER', 'BILLING_PERIOD', 'MONTHLY', 'YEARLY']),
})

export const subscriptionStatusSchema = z.enum([
  'TRIALING',
  'PENDING_PAYMENT',
  'ACTIVE',
  'PAST_DUE',
  'CANCELED',
  'EXPIRED',
])
export type SubscriptionStatus = z.infer<typeof subscriptionStatusSchema>

export const subscriptionViewSchema = z.strictObject({
  subscription_id: z.uuid(),
  status: subscriptionStatusSchema,
  plan_id: z.uuid(),
  plan_version: z.number().int().positive(),
  version: z.number().int().positive(),
  period_start: moment,
  period_end: moment,
  reason: z.string(),
  created_at: moment,
  updated_at: moment,
})
export type SubscriptionView = z.infer<typeof subscriptionViewSchema>

export const quotaViewSchema = z.strictObject({
  metric_code: z.string().regex(/^\S+$/),
  used: z.number().int().nonnegative(),
  limit: z.number().int().positive().nullable(),
  remaining: z.number().int().nonnegative().nullable(),
  window_start: moment,
  window_end: moment,
})
export type QuotaView = z.infer<typeof quotaViewSchema>

export const planSnapshotSchema = z.strictObject({
  plan_id: z.uuid(),
  code: z.string().regex(/^\S+$/),
  name: z.string().min(1),
  description: z.string(),
  price,
  billing_interval: z.enum(['MONTHLY', 'YEARLY']),
  trial_duration_days: z.number().int().nonnegative(),
  status: z.enum(['ACTIVE', 'ARCHIVED']),
  effective_at: moment,
  entitlements: z.array(entitlementSchema),
})
export type PlanSnapshot = z.infer<typeof planSnapshotSchema>

export const currentSubscriptionSchema = z.strictObject({
  subscription: subscriptionViewSchema,
  plan: planSnapshotSchema,
  quota: z.array(quotaViewSchema),
  scheduled: subscriptionViewSchema.nullable(),
})
export type CurrentSubscription = z.infer<typeof currentSubscriptionSchema>

export const subscriptionResultSchema = z.strictObject({
  subscription: subscriptionViewSchema,
  scheduled: subscriptionViewSchema.nullable(),
})
export type SubscriptionResult = z.infer<typeof subscriptionResultSchema>

export const trialRequestSchema = z.strictObject({})
const version = z.number().int().positive().max(2147483646)
export const subscriptionCommandSchema = z.discriminatedUnion('action', [
  z.strictObject({
    action: z.literal('START_TRIAL'),
    confirm: z.literal(true),
    expected_version: z.literal(0),
  }),
  z.strictObject({
    action: z.literal('CHANGE_PLAN'),
    confirm: z.literal(true),
    expected_version: version,
    plan_id: z.uuid(),
    plan_version: version,
  }),
  z.strictObject({
    action: z.literal('CANCEL_AT_PERIOD_END'),
    confirm: z.literal(true),
    expected_version: version,
  }),
])
export type SubscriptionCommand = z.infer<typeof subscriptionCommandSchema>
export const overviewSchema = z.strictObject({
  current: currentSubscriptionSchema.nullable(),
  cancel_at_period_end: z.boolean(),
  plans: z.array(z.strictObject({ plan: planSnapshotSchema, version })),
  history: z
    .array(
      z.strictObject({
        action: z.enum(['START_TRIAL', 'CHANGE_PLAN', 'CANCEL_AT_PERIOD_END']),
        recorded_at: moment,
        plan_id: z.uuid(),
        plan_version: version,
        status: subscriptionStatusSchema,
      }),
    )
    .max(20),
})

const STATUS_LABELS: Record<SubscriptionStatus, string> = {
  TRIALING: 'Trial',
  PENDING_PAYMENT: 'Pending payment',
  ACTIVE: 'Active',
  PAST_DUE: 'Past due',
  CANCELED: 'Canceled',
  EXPIRED: 'Expired',
}

export function statusLabel(status: SubscriptionStatus) {
  return STATUS_LABELS[status]
}

const METRIC_LABELS: Record<string, string> = {
  AI_REQUEST: 'AI requests',
  OCR: 'Receipt scans',
  IMPORT_ROW: 'Imported rows',
  SYNC_RUN: 'Catalog syncs',
}

export function metricLabel(code: string) {
  return METRIC_LABELS[code] ?? code
}
