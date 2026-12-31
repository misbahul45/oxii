import { z } from 'zod'

const positive = /^[1-9]\d{0,11}$/
const price = z.strictObject({
  amount: z.string().regex(/^(0|[1-9]\d{0,11})$/),
  currency: z.literal('IDR'),
})
const entitlement = z
  .strictObject({
    feature_code: z.string().regex(/^\S+$/),
    metric_code: z.string().regex(/^\S+$/).nullable(),
    enabled: z.boolean(),
    quota_limit: z.string().regex(positive).nullable(),
    reset_policy: z.enum(['NEVER', 'BILLING_PERIOD', 'MONTHLY', 'YEARLY']),
  })
  .refine((item) => item.enabled || item.quota_limit === null)

export const changeSchema = z
  .strictObject({
    plan_id: z.uuid(),
    expected_version: z.number().int().positive(),
    effective_at: z.iso.datetime().nullable(),
    reason: z.string().trim().min(1).max(180),
    confirm: z.literal(true),
    price: price.optional(),
    entitlement_changes: z.array(entitlement).min(1).optional(),
  })
  .refine((change) => change.price || change.entitlement_changes)

export const revisionSchema = z.object({
  version: z.number().int().positive(),
  recorded_at: z.iso.datetime({ offset: true }),
  actor_account_id: z.uuid().nullable(),
  reason: z.string(),
  plan: z.object({
    plan_id: z.uuid(),
    code: z.string(),
    name: z.string(),
    price,
    effective_at: z.iso.datetime({ offset: true }),
    entitlements: z.array(entitlement),
  }),
})
export const catalogSchema = z.object({
  items: z.array(z.object({ current: revisionSchema, scheduled: revisionSchema.nullable() })),
})
export const historySchema = z.object({ items: z.array(revisionSchema).max(20) })
export type RecordVersion = z.infer<typeof revisionSchema>
export type Terms = { price: string; limits: Record<string, string | null> }
export type Draft = Terms & { date: string; reason: string }

function key(item: z.infer<typeof entitlement>) {
  return JSON.stringify([item.feature_code, item.metric_code])
}

export function toRevision(record: RecordVersion) {
  const limits: Terms['limits'] = {}
  for (const item of record.plan.entitlements) {
    limits[key(item)] = item.enabled ? (item.quota_limit ?? 'Unlimited') : null
  }
  return {
    price: record.plan.price.amount,
    limits,
    version: record.version,
    effectiveAt: new Date(record.plan.effective_at).toISOString(),
    recordedAt: new Date(record.recorded_at).toISOString(),
    actor: record.actor_account_id ?? 'System',
    reason: record.reason,
  }
}
export type Revision = ReturnType<typeof toRevision>

export function toPlan({ current, scheduled }: z.infer<typeof catalogSchema>['items'][number]) {
  const active = toRevision(current)
  return {
    ...current.plan,
    active,
    versions: scheduled ? [active, toRevision(scheduled)] : [active],
  }
}
export type Plan = ReturnType<typeof toPlan>

export function propose(plan: Plan, draft: Draft, today: string) {
  const { date, price, limits } = draft
  const reason = draft.reason.trim()
  const invalid = (field: string, error: string) => ({ ok: false as const, field, error })
  const digits = 'Enter 1 to 12 digits without a leading zero.'
  if (plan.code === 'TRIAL' ? price !== '0' : !positive.test(price)) return invalid('price', digits)
  const changes = []
  for (const item of plan.entitlements) {
    const field = key(item)
    const value = limits[field]
    if (value === plan.active.limits[field]) continue
    if (value !== null && (!value || !positive.test(value))) return invalid(field, digits)
    changes.push({ ...item, enabled: value !== null, quota_limit: value })
  }
  if (!z.iso.date().safeParse(date).success || date < today) {
    return invalid('date', 'Choose today or a future date in UTC.')
  }
  if (!reason || reason.length > 180)
    return invalid('reason', 'Enter a reason of 1 to 180 characters.')
  const repriced = price !== plan.active.price
  if (!repriced && !changes.length)
    return invalid('plan', 'Change the price or a feature limit first.')
  return {
    ok: true as const,
    body: {
      plan_id: plan.plan_id,
      expected_version: plan.active.version,
      reason,
      confirm: true,
      effective_at: date === today ? null : `${date}T00:00:00.000Z`,
      ...(repriced && { price: { amount: price, currency: 'IDR' } }),
      ...(changes.length > 0 && { entitlement_changes: changes }),
    },
  }
}
