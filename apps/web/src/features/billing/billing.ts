import { z } from 'zod'

import { planSnapshotSchema, quotaViewSchema, subscriptionViewSchema } from './subscription'

const moment = z.iso.datetime({ offset: true })
const idrAmount = z.string().regex(/^(0|[1-9]\d{0,12})$/)
const positive = z.number().int().positive().max(2147483646)

export const quotaOverviewSchema = z.strictObject({
  subscription: subscriptionViewSchema.nullable(),
  plan: planSnapshotSchema.nullable(),
  quota: z.array(quotaViewSchema),
  scheduled: subscriptionViewSchema.nullable(),
  calculated_at: moment,
})
export type QuotaOverview = z.infer<typeof quotaOverviewSchema>

export const calculatedSchema = z.strictObject({
  status: z.literal('calculated'),
  subscription: subscriptionViewSchema.nullable(),
  quota: z.array(quotaViewSchema),
})

export const limitRequestSchema = z.strictObject({
  metric_code: z.literal('AI_REQUEST'),
  quantity: z.number().int().min(1).max(1_000_000_000),
})
export type LimitRequest = z.infer<typeof limitRequestSchema>

export const limitDecisionSchema = z.strictObject({
  decision: z.enum(['ALLOWED', 'REJECTED']),
  reason: z.string(),
  quota: quotaViewSchema.nullable(),
  plans: z.array(z.strictObject({ plan: planSnapshotSchema, version: positive })),
})
export type LimitDecision = z.infer<typeof limitDecisionSchema>

export const paymentViewSchema = z.strictObject({
  payment_id: z.uuid(),
  invoice_id: z.uuid(),
  provider: z.string(),
  provider_payment_id: z.string(),
  amount: idrAmount,
  currency: z.literal('IDR'),
  status: z.enum(['VERIFIED', 'REJECTED']),
  recorded_at: moment,
})
export type PaymentView = z.infer<typeof paymentViewSchema>

export const invoiceViewSchema = z.strictObject({
  invoice_id: z.uuid(),
  subscription_id: z.uuid(),
  provider: z.string(),
  provider_invoice_id: z.string(),
  amount: idrAmount,
  currency: z.literal('IDR'),
  status: z.enum(['OPEN', 'PAID', 'VOID']),
  plan_id: z.uuid(),
  plan_version: positive,
  period_start: moment,
  period_end: moment,
  issued_at: moment,
  paid_at: moment.nullable(),
})
export type InvoiceView = z.infer<typeof invoiceViewSchema>

export const invoiceDetailSchema = invoiceViewSchema.extend({
  payments: z.array(paymentViewSchema),
})
export type InvoiceDetail = z.infer<typeof invoiceDetailSchema>

export const invoicesListSchema = z.strictObject({
  items: z.array(invoiceViewSchema).max(20),
})

export const paymentsListSchema = z.strictObject({
  items: z.array(paymentViewSchema).max(20),
})

export const checkoutRequestSchema = z.strictObject({
  subscription_id: z.uuid(),
})

export const checkoutResultSchema = z.strictObject({
  invoice: invoiceViewSchema,
  checkout: z.strictObject({
    provider: z.string(),
    provider_invoice_id: z.string(),
    status: z.literal('PENDING'),
  }),
})
export type CheckoutResult = z.infer<typeof checkoutResultSchema>
