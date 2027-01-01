import { z } from 'zod'

export const IMPORT_JOB_STATES = ['uploaded', 'validated', 'confirmed', 'failed'] as const
export const IMPORT_ROW_STATES = [
  'pending',
  'valid',
  'conflict',
  'applied',
  'failed',
] as const

export type ImportJobState = (typeof IMPORT_JOB_STATES)[number]
export type ImportRowState = (typeof IMPORT_ROW_STATES)[number]

export const workspaceSlugSchema = z.string().trim().min(1).max(100)

export const importIdSchema = z.uuid()

export const importRowSchema = z.object({
  row_id: z.uuid().nullable(),
  import_id: z.string(),
  row_number: z.number().int(),
  source_key: z.string().nullable(),
  state: z.enum(IMPORT_ROW_STATES),
  validation_errors: z.array(z.string()),
  target_id: z.string().nullable(),
})

export type ImportRow = z.infer<typeof importRowSchema>

export const importSummarySchema = z.object({
  total: z.number().int(),
  valid: z.number().int().optional(),
  conflicts: z.number().int().optional(),
  applied: z.number().int().optional(),
  failed: z.number().int().optional(),
})

export const importPreviewSchema = z.object({
  status: z.enum(IMPORT_JOB_STATES),
  import_id: z.string(),
  source_name: z.string().nullable(),
  connection_id: z.string().nullable(),
  mapping: z.record(z.string(), z.string()),
  file_checksum: z.string().nullable(),
  summary: importSummarySchema,
  version: z.number().int(),
  reason: z.string().nullable(),
  confirmed_at: z.string().nullable(),
  rows: z.array(importRowSchema),
  request_id: z.string().nullable().optional(),
  applied: z.number().int().optional(),
  failed: z.number().int().optional(),
})

export type ImportPreview = z.infer<typeof importPreviewSchema>

export const importListDataSchema = z.object({
  items: z.array(
    z.object({
      import_id: z.string(),
      source_name: z.string().nullable(),
      state: z.enum(IMPORT_JOB_STATES),
      summary: importSummarySchema,
      version: z.number().int(),
      updated_at: z.string().nullable(),
    }),
  ),
  total: z.number().int(),
})

export const previewImportBodySchema = z.strictObject({
  workspace_slug: workspaceSlugSchema,
  source_name: z.string().trim().min(1).max(200),
  mapping: z.record(z.string(), z.string()).refine((value) => Object.keys(value).length > 0, {
    message: 'Pemetaan kolom wajib diisi',
  }),
  rows: z.array(z.record(z.string(), z.json())).min(1).max(1000),
  connection_id: z.uuid().optional(),
  expected_version: z.number().int().min(1).optional(),
})

export type PreviewImportBody = z.infer<typeof previewImportBodySchema>

export const confirmImportBodySchema = z.strictObject({
  workspace_slug: workspaceSlugSchema,
  expected_version: z.number().int().min(1),
  mapping: z.record(z.string(), z.string()).optional(),
})

export type ConfirmImportBody = z.infer<typeof confirmImportBodySchema>

export const importQuerySchema = z.strictObject({
  workspace_slug: workspaceSlugSchema,
})
