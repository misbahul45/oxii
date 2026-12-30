import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const actionProposeBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    product_id: z.uuid('ID produk tidak valid'),
    amount: z
      .number()
      .int('Harga harus bilangan bulat')
      .min(0, 'Harga tidak boleh negatif')
      .max(99999999999999999999, 'Harga terlalu besar'),
    reason: z.string().trim().min(1, 'Alasan wajib diisi').max(500, 'Maksimal 500 karakter'),
    expected_version: z.number().int().min(1, 'Versi harga saat ini minimal 1'),
  })
  .strict()

export const actionProposalResultSchema = z.object({
  action_id: z.uuid(),
  workspace_slug: z.string().min(1),
  status: z.literal('proposed'),
  version: z.number().int().min(1),
  amount: z.number().int().min(0),
  reason: z.string().min(1),
  policy_version: z.string().min(1),
  created_at: z.string().min(1),
})

export const actionCancelBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    expected_version: z.number().int().min(1, 'Versi usulan minimal 1'),
    reason: z
      .string()
      .trim()
      .min(1, 'Alasan pembatalan wajib diisi')
      .max(500, 'Maksimal 500 karakter'),
  })
  .strict()

export const actionCancelResultSchema = z.object({
  action_id: z.uuid(),
  status: z.string().min(1),
  version: z.number().int().min(1),
  actor_id: z.uuid().nullable(),
  reason: z.string().nullable(),
  recorded_at: z.string().nullable(),
})

export type ActionProposeBody = z.infer<typeof actionProposeBodySchema>
export type ActionProposalResult = z.infer<typeof actionProposalResultSchema>
export type ActionCancelBody = z.infer<typeof actionCancelBodySchema>
export type ActionCancelResult = z.infer<typeof actionCancelResultSchema>
