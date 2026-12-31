import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

const dateString = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Tanggal harus berformat YYYY-MM-DD')

export const signalReviewBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    baseline_start: dateString,
    baseline_end: dateString,
    current_start: dateString,
    current_end: dateString,
  })
  .strict()

export const signalResultSchema = z.object({
  alert_id: z.uuid(),
  tenant_id: z.uuid(),
  metric_id: z.uuid(),
  status: z.string().min(1),
  evidence_version: z.number().int().min(1),
  baseline_version: z.number().int().min(1),
  current_version: z.number().int().min(1),
  baseline_start: z.string().min(1),
  baseline_end: z.string().min(1),
  current_start: z.string().min(1),
  current_end: z.string().min(1),
  baseline_value: z.number().int(),
  current_value: z.number().int(),
  change: z.number().int(),
  timezone: z.string().min(1),
  currency: z.string().min(1),
  reason: z.string().nullish(),
})

export const signalAcknowledgeBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    expected_version: z.number().int().min(1, 'Versi bukti minimal 1'),
    reason: z.string().trim().min(1, 'Alasan pengakuan wajib diisi').max(2000),
  })
  .strict()

export const signalAcknowledgeResultSchema = z.object({
  alert_id: z.uuid(),
  tenant_id: z.uuid(),
  status: z.string().min(1),
  evidence_version: z.number().int().min(1),
  actor_id: z.uuid().nullable(),
  reason: z.string().nullable(),
  recorded_at: z.string().nullable(),
})

export type SignalReviewBody = z.infer<typeof signalReviewBodySchema>
export type SignalResult = z.infer<typeof signalResultSchema>
export type SignalAcknowledgeBody = z.infer<typeof signalAcknowledgeBodySchema>
export type SignalAcknowledgeResult = z.infer<typeof signalAcknowledgeResultSchema>
