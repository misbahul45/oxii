import { z } from 'zod'

const WORKSPACE_SLUG_PATTERN = /^[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])?$/

export const knowledgeWorkspaceSlugSchema = z
  .string()
  .trim()
  .toLowerCase()
  .min(3, 'Slug harus terdiri dari 3 hingga 63 karakter')
  .max(63, 'Slug harus terdiri dari 3 hingga 63 karakter')
  .regex(WORKSPACE_SLUG_PATTERN, 'Slug hanya boleh berisi huruf kecil, angka, dan tanda hubung')

export const knowledgeVersionIdSchema = z.uuid()

export const knowledgeDocumentQuerySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    q: z.string().trim().max(200, 'Kata kunci maksimal 200 karakter').default(''),
    limit: z.coerce.number().int().min(1).max(50).default(50),
    offset: z.coerce.number().int().min(0).default(0),
  })
  .strict()

export const knowledgeVersionQuerySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
  })
  .strict()

export const knowledgeDocumentItemSchema = z.object({
  document_id: z.uuid(),
  version_id: z.uuid(),
  subject: z.string().min(1),
  version: z.number().int().min(1),
  published_at: z.string().min(1),
  digest: z.string().regex(/^[0-9a-f]{64}$/, 'Digest harus berupa hash SHA-256 hex'),
  excerpt: z.string(),
})

export const knowledgeDocumentListDataSchema = z.object({
  items: z.array(knowledgeDocumentItemSchema),
  limit: z.number().int().min(0),
  offset: z.number().int().min(0),
})

export const knowledgePublishBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    document_id: z.uuid(),
    subject: z.string().trim().min(1, 'Subjek wajib diisi').max(150, 'Maksimal 150 karakter'),
    version: z.coerce.number().int().min(1, 'Versi minimal 1'),
    content: z
      .string()
      .trim()
      .min(1, 'Isi dokumen wajib diisi')
      .max(16000, 'Maksimal 16000 karakter'),
  })
  .strict()

export const knowledgePublishResultSchema = z.object({
  status: z.literal('published'),
  subject: z.string().min(1),
  document_id: z.uuid(),
  version_id: z.uuid(),
  version: z.number().int().min(1),
})

export const knowledgeVersionItemSchema = z.object({
  version_id: z.uuid(),
  version: z.number().int().min(1),
  active: z.boolean(),
  source_name: z.string().nullable(),
  source_mime: z.string().nullable(),
  published_at: z.string().min(1),
  digest: z.string().regex(/^[0-9a-f]{64}$/, 'Digest harus berupa hash SHA-256 hex'),
  archived_at: z.string().nullable(),
})

export const knowledgeVersionListDataSchema = z.object({
  items: z.array(knowledgeVersionItemSchema),
})

export const knowledgeArchiveBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    document_id: z.uuid(),
    version_id: z.uuid(),
  })
  .strict()

export const knowledgeArchiveResultSchema = z.object({
  document_id: z.uuid(),
  version_id: z.uuid(),
  archived: z.literal(true),
})

export const knowledgeSourceSchema = z.object({
  source_name: z.string().optional(),
  source_mime: z.string().optional(),
  chunk_count: z.number().int().positive().optional(),
  document_id: z.uuid(),
  version_id: z.uuid(),
  subject: z.string().min(1),
  version: z.number().int().min(1),
  published_at: z.string().min(1),
  digest: z.string().regex(/^[0-9a-f]{64}$/, 'Digest harus berupa hash SHA-256 hex'),
  content: z.string(),
  archived_at: z.string().nullable(),
})

export type KnowledgeDocumentQuery = z.infer<typeof knowledgeDocumentQuerySchema>
export type KnowledgeDocumentItem = z.infer<typeof knowledgeDocumentItemSchema>
export type KnowledgeDocumentListData = z.infer<typeof knowledgeDocumentListDataSchema>
export type KnowledgePublishBody = z.infer<typeof knowledgePublishBodySchema>
export type KnowledgePublishResult = z.infer<typeof knowledgePublishResultSchema>
export type KnowledgeSource = z.infer<typeof knowledgeSourceSchema>
export type KnowledgeVersionItem = z.infer<typeof knowledgeVersionItemSchema>
export type KnowledgeVersionListData = z.infer<typeof knowledgeVersionListDataSchema>
export type KnowledgeArchiveBody = z.infer<typeof knowledgeArchiveBodySchema>
export type KnowledgeArchiveResult = z.infer<typeof knowledgeArchiveResultSchema>
