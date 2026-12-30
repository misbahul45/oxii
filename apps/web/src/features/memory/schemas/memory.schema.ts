import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const memoryConfirmBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    preference: z
      .string()
      .trim()
      .min(1, 'Preferensi wajib diisi')
      .max(16000, 'Maksimal 16000 karakter'),
    version_id: z.uuid('ID versi sumber tidak valid'),
  })
  .strict()

export const memoryConfirmResultSchema = z.object({
  id: z.uuid(),
  workspace_slug: z.string().min(1),
  preference: z.string().min(1),
  version_id: z.uuid(),
  document_id: z.uuid(),
  digest: z.string().regex(/^[0-9a-f]{64}$/),
  version: z.number().int().min(1),
  status: z.literal('confirmed'),
})

export const memoryItemSchema = z.object({
  id: z.uuid(),
  preference: z.string().min(1),
  version_id: z.uuid(),
  document_id: z.uuid(),
  digest: z.string().regex(/^[0-9a-f]{64}$/),
  version: z.number().int().min(1),
  confirmed_at: z.string().min(1),
  revoked_at: z.string().nullable(),
  correction: z.string().nullable(),
})

export const memoryListDataSchema = z.object({
  items: z.array(memoryItemSchema),
})

export const memoryRevokeBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    expected_version: z.number().int().min(1, 'Versi memori minimal 1'),
    correction: z
      .string()
      .trim()
      .min(1, 'Koreksi wajib diisi')
      .max(500, 'Maksimal 500 karakter'),
  })
  .strict()

export const memoryRevokeResultSchema = z.object({
  id: z.uuid(),
  workspace_slug: z.string().min(1),
  version: z.number().int().min(1),
  revoked_at: z.string().nullable(),
  correction: z.string().nullable(),
  status: z.literal('revoked'),
})

export type MemoryConfirmBody = z.infer<typeof memoryConfirmBodySchema>
export type MemoryConfirmResult = z.infer<typeof memoryConfirmResultSchema>
export type MemoryItem = z.infer<typeof memoryItemSchema>
export type MemoryListData = z.infer<typeof memoryListDataSchema>
export type MemoryRevokeBody = z.infer<typeof memoryRevokeBodySchema>
export type MemoryRevokeResult = z.infer<typeof memoryRevokeResultSchema>
