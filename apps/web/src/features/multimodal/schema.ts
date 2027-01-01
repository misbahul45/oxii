import { z } from 'zod'

export const slug = z.string().trim().min(1).max(100)
export const correction = z.strictObject({
  document_id: z.uuid(),
  workspace_slug: slug,
  expected_version: z.number().int().positive(),
  merchant: z.string().trim().min(1).max(150),
  total: z.number().int().positive().max(999999999999),
})
export const receipt = correction.omit({ expected_version: true, workspace_slug: true }).extend({
  version: z.number().int().positive(),
  created_at: z.iso.datetime({ offset: true }),
  corrected_at: z.iso.datetime({ offset: true }).optional(),
  confidence: z.number().int().min(0).max(100),
  status: z.literal('previewed'),
  digest: z.string().regex(/^[a-f0-9]{64}$/),
})
export const history = z.strictObject({ receipts: z.array(receipt) })
export type Receipt = z.infer<typeof receipt>
