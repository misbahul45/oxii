import { z } from 'zod'

const WORKSPACE_SLUG_PATTERN = /^[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])?$/

function isValidIanaTimezone(value: string): boolean {
  try {
    Intl.DateTimeFormat(undefined, { timeZone: value })
    return true
  } catch {
    return false
  }
}

export const workspaceIdSchema = z.uuid()

export const workspaceCurrencySchema = z.literal('IDR')

export const workspaceTextSchema = z
  .string()
  .trim()
  .min(1, 'Kolom ini wajib diisi')
  .max(200, 'Maksimal 200 karakter')

export const workspaceSlugSchema = z
  .string()
  .trim()
  .toLowerCase()
  .min(3, 'Slug harus terdiri dari 3 hingga 63 karakter')
  .max(63, 'Slug harus terdiri dari 3 hingga 63 karakter')
  .regex(WORKSPACE_SLUG_PATTERN, 'Slug hanya boleh berisi huruf kecil, angka, dan tanda hubung')

export const workspaceTimezoneSchema = z
  .string()
  .trim()
  .min(1, 'Zona waktu wajib diisi')
  .max(64, 'Zona waktu tidak valid')
  .refine(isValidIanaTimezone, 'Zona waktu harus menggunakan format IANA yang valid')

export const workspaceListQuerySchema = z
  .object({
    limit: z.coerce.number().int().min(1).max(100).default(20),
    offset: z.coerce.number().int().min(0).default(0),
  })
  .strict()

export const workspaceSelectBodySchema = z
  .object({
    slug: workspaceSlugSchema,
    expected_version: z.number().int().min(1).optional(),
  })
  .strict()

export const workspaceSwitchBodySchema = z
  .object({
    slug: workspaceSlugSchema.optional(),
    expected_version: z.number().int().min(1).optional(),
  })
  .strict()

export const workspaceCreateBodySchema = z
  .object({
    name: workspaceTextSchema,
    slug: workspaceSlugSchema,
    currency: workspaceCurrencySchema.default('IDR'),
    timezone: workspaceTimezoneSchema.default('Asia/Jakarta'),
    business_hours: z.record(z.string(), z.unknown()).default({}),
  })
  .strict()

export const workspaceUpdateBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
    name: workspaceTextSchema.optional(),
    currency: workspaceCurrencySchema.optional(),
    timezone: workspaceTimezoneSchema.optional(),
    business_hours: z.record(z.string(), z.unknown()).optional(),
  })
  .strict()

export const workspaceBranchBodySchema = z
  .object({
    name: workspaceTextSchema,
    code: workspaceTextSchema,
  })
  .strict()

export const workspaceBranchUpdateBodySchema = z
  .object({
    name: workspaceTextSchema.optional(),
    code: workspaceTextSchema.optional(),
  })
  .strict()

export const workspaceBranchSummarySchema = z.object({
  id: z.uuid(),
  tenant_id: z.uuid().optional(),
  name: z.string().min(1),
  code: z.string().min(1),
})

export const workspaceSummarySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  slug: z.string().min(1),
  status: z.string().min(1),
  version: z.number().int().min(1),
  membership_role: z.string().min(1),
  membership_status: z.string().min(1),
})

export const workspaceDetailSchema = z.object({
  id: z.uuid(),
  tenant_id: z.uuid(),
  name: z.string().min(1),
  slug: z.string().min(1),
  workspace_slug: z.string().min(1),
  status: z.string().min(1),
  version: z.number().int().min(1),
  membership_role: z.string().min(1),
  membership_status: z.string().min(1),
  currency: workspaceCurrencySchema,
  timezone: z.string().min(1),
  business_hours: z.record(z.string(), z.unknown()),
  branches: z.array(workspaceBranchSummarySchema),
})

export const workspaceListDataSchema = z.object({
  items: z.array(workspaceSummarySchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const workspaceMemberSummarySchema = z.object({
  id: z.uuid(),
  user_id: z.uuid(),
  email: z.string().min(1),
  role: z.string().min(1),
  status: z.string().min(1),
  user_status: z.string().min(1),
})

export const workspaceMemberListDataSchema = z.object({
  items: z.array(workspaceMemberSummarySchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const workspaceSelectionResultSchema = z
  .object({
    status: z.literal('active'),
    workspace: workspaceDetailSchema,
    event_type: z.enum(['workspace.active.v1', 'workspace.switched.v1']),
    session_id: z.uuid().optional(),
  })
  .strict()

export const workspaceSessionUpstreamSchema = z.object({
  status: z.literal('active'),
  event_type: z.enum(['workspace.active.v1', 'workspace.switched.v1']),
  token: z.string().min(1),
  session_id: z.uuid(),
  workspace: workspaceDetailSchema,
})

export const ownershipTransferBodySchema = z
  .object({
    new_owner_user_id: z.uuid(),
    expected_version: z.number().int().min(1),
  })
  .strict()

export const ownershipTransferDataSchema = z.object({
  workspace_id: z.uuid(),
  previous_owner_user_id: z.uuid(),
  new_owner_user_id: z.uuid(),
  version: z.number().int().min(1),
})

export const workspaceArchiveBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
  })
  .strict()

export const workspaceArchiveDataSchema = z.object({
  workspace_id: z.uuid(),
  status: z.literal('archived'),
  revoked_sessions: z.number().int().min(0),
  version: z.number().int().min(1),
})

export type WorkspaceSelectBody = z.infer<typeof workspaceSelectBodySchema>
export type WorkspaceSwitchBody = z.infer<typeof workspaceSwitchBodySchema>
export type WorkspaceCreateBody = z.infer<typeof workspaceCreateBodySchema>
export type WorkspaceUpdateBody = z.infer<typeof workspaceUpdateBodySchema>
export type WorkspaceBranchBody = z.infer<typeof workspaceBranchBodySchema>
export type WorkspaceBranchUpdateBody = z.infer<typeof workspaceBranchUpdateBodySchema>
export type WorkspaceBranchSummary = z.infer<typeof workspaceBranchSummarySchema>
export type WorkspaceSummary = z.infer<typeof workspaceSummarySchema>
export type WorkspaceDetail = z.infer<typeof workspaceDetailSchema>
export type WorkspaceListData = z.infer<typeof workspaceListDataSchema>
export type WorkspaceMemberSummary = z.infer<typeof workspaceMemberSummarySchema>
export type WorkspaceMemberListData = z.infer<typeof workspaceMemberListDataSchema>
export type WorkspaceSelectionResult = z.infer<typeof workspaceSelectionResultSchema>
export type OwnershipTransferBody = z.infer<typeof ownershipTransferBodySchema>
export type OwnershipTransferData = z.infer<typeof ownershipTransferDataSchema>
export type WorkspaceArchiveBody = z.infer<typeof workspaceArchiveBodySchema>
export type WorkspaceArchiveData = z.infer<typeof workspaceArchiveDataSchema>
