import { z } from 'zod'

export const TEAM_INVITABLE_ROLES = ['admin', 'manager', 'staff', 'approver', 'viewer'] as const

export const TEAM_ALL_PERMISSIONS = [
  'team:use',
  'team:invite',
  'team:manage_members',
  'team:manage_roles',
  'team:manage_permissions',
  'team:view_activity',
  'workspace:use',
  'workspace:configure',
  'jobs:read',
  'jobs:write',
  'approvals:review',
  'approvals:decide',
  'policies:manage',
  'audit:read',
] as const

export const TEAM_INVITATION_STATUSES = [
  'pending',
  'accepted',
  'rejected',
  'revoked',
  'expired',
] as const

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

export const teamIdSchema = z.uuid()

export const teamInvitableRoleSchema = z.enum(TEAM_INVITABLE_ROLES)

export const teamPermissionSchema = z.enum(TEAM_ALL_PERMISSIONS)

export const teamInvitationStatusSchema = z.enum(TEAM_INVITATION_STATUSES)

export const teamEmailSchema = z
  .string()
  .trim()
  .toLowerCase()
  .min(3, 'Email address is required.')
  .max(320, 'Email address must be 320 characters or fewer.')
  .regex(EMAIL_PATTERN, 'Enter a valid email address.')

export const teamReasonSchema = z
  .string()
  .trim()
  .max(500, 'Reason must be 500 characters or fewer.')

export const teamTokenSchema = z
  .string()
  .trim()
  .min(16, 'Invitation token must be between 16 and 256 characters.')
  .max(256, 'Invitation token must be between 16 and 256 characters.')

export const teamListQuerySchema = z
  .object({
    limit: z.coerce.number().int().min(1).max(100).default(20),
    offset: z.coerce.number().int().min(0).default(0),
  })
  .strict()

export const teamInvitationsQuerySchema = z
  .object({
    limit: z.coerce.number().int().min(1).max(100).default(20),
    offset: z.coerce.number().int().min(0).default(0),
    status: teamInvitationStatusSchema.optional(),
  })
  .strict()

export const teamInviteBodySchema = z
  .object({
    email: teamEmailSchema,
    role: teamInvitableRoleSchema,
    expires_in_hours: z.number().int().min(1).max(336).default(72),
    reason: teamReasonSchema.nullable().optional(),
  })
  .strict()

export const teamRevokeBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
    reason: teamReasonSchema.nullable().optional(),
  })
  .strict()

export const teamTokenBodySchema = z
  .object({
    token: teamTokenSchema,
  })
  .strict()

export const teamRoleUpdateBodySchema = z
  .object({
    role: teamInvitableRoleSchema,
    expected_version: z.number().int().min(1),
    reason: teamReasonSchema.nullable().optional(),
  })
  .strict()

export const teamRemoveMemberBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
    reassign_to_user_id: z.uuid().nullable().optional(),
    reason: teamReasonSchema.nullable().optional(),
  })
  .strict()

export const teamPermissionUpdateBodySchema = z
  .object({
    role: teamInvitableRoleSchema,
    permission: z
      .string()
      .trim()
      .pipe(teamPermissionSchema)
      .refine(
        (value) => value !== 'team:manage_permissions',
        'team:manage_permissions is reserved exclusively for workspace owners.',
      ),
    granted: z.boolean(),
  })
  .strict()

export const teamInvitationSummarySchema = z.object({
  id: z.uuid(),
  tenant_id: z.uuid(),
  email: z.string().min(1),
  role: z.string().min(1),
  permissions: z.array(z.string()),
  status: z.string().min(1),
  version: z.number().int().min(1),
  invited_by_user_id: z.uuid(),
  expires_at: z.string().min(1),
  accepted_at: z.string().nullable().optional(),
  revoked_at: z.string().nullable().optional(),
  created_at: z.string().min(1),
})

export const teamInviteDataSchema = z.object({
  status: z.literal('invited'),
  invitation: teamInvitationSummarySchema,
  event_type: z.literal('team.invited.v1'),
  invite_token: z.string().nullable().optional(),
})

export const teamInvitationListDataSchema = z.object({
  items: z.array(teamInvitationSummarySchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const teamInvitationDecisionDataSchema = z.object({
  status: z.enum(['accepted', 'rejected', 'revoked']),
  invitation: teamInvitationSummarySchema,
  membership_id: z.uuid().nullable().optional(),
  event_type: z.string().min(1),
})

export const teamMemberSummarySchema = z.object({
  member_id: z.uuid(),
  user_id: z.uuid(),
  email: z.string().min(1),
  role: z.string().min(1),
  status: z.string().min(1),
  effective_permissions: z.array(z.string()),
  active_jobs_count: z.number().int().min(0),
  created_at: z.string().min(1),
})

export const teamMemberListDataSchema = z.object({
  items: z.array(teamMemberSummarySchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const teamMemberRemoveDataSchema = z.object({
  member_id: z.uuid(),
  user_id: z.uuid(),
  status: z.literal('revoked'),
  reassigned_jobs_count: z.number().int().min(0),
  revoked_sessions_count: z.number().int().min(0),
  version: z.number().int().min(1),
  event_type: z.literal('team.member_removed.v1'),
})

export const teamRoleUpdateDataSchema = z.object({
  member_id: z.uuid(),
  user_id: z.uuid(),
  role: z.string().min(1),
  effective_permissions: z.array(z.string()),
  version: z.number().int().min(1),
  event_type: z.literal('team.role_updated.v1'),
})

export const teamPermissionOverrideSummarySchema = z.object({
  role: z.string().min(1),
  permission: z.string().min(1),
  granted: z.boolean(),
  version: z.number().int().min(1),
  updated_at: z.string().min(1),
})

export const teamPermissionsDataSchema = z.object({
  defaults: z.record(z.string(), z.array(z.string())),
  overrides: z.array(teamPermissionOverrideSummarySchema),
  effective: z.record(z.string(), z.array(z.string())),
})

export const teamActivityItemSchema = z.object({
  id: z.uuid(),
  action: z.string().min(1),
  resource_type: z.string().min(1),
  resource_id: z.string().nullable().optional(),
  actor_user_id: z.uuid().nullable().optional(),
  details: z.record(z.string(), z.unknown()).nullable().optional(),
  created_at: z.string().min(1),
})

export const teamActivityListDataSchema = z.object({
  items: z.array(teamActivityItemSchema),
  total: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export type TeamInvitableRole = z.infer<typeof teamInvitableRoleSchema>
export type TeamPermission = z.infer<typeof teamPermissionSchema>
export type TeamInvitationStatus = z.infer<typeof teamInvitationStatusSchema>
export type TeamInviteBody = z.infer<typeof teamInviteBodySchema>
export type TeamRevokeBody = z.infer<typeof teamRevokeBodySchema>
export type TeamTokenBody = z.infer<typeof teamTokenBodySchema>
export type TeamRoleUpdateBody = z.infer<typeof teamRoleUpdateBodySchema>
export type TeamRemoveMemberBody = z.infer<typeof teamRemoveMemberBodySchema>
export type TeamPermissionUpdateBody = z.infer<typeof teamPermissionUpdateBodySchema>
export type TeamInvitationSummary = z.infer<typeof teamInvitationSummarySchema>
export type TeamInviteData = z.infer<typeof teamInviteDataSchema>
export type TeamInvitationListData = z.infer<typeof teamInvitationListDataSchema>
export type TeamInvitationDecisionData = z.infer<typeof teamInvitationDecisionDataSchema>
export type TeamMemberSummary = z.infer<typeof teamMemberSummarySchema>
export type TeamMemberListData = z.infer<typeof teamMemberListDataSchema>
export type TeamMemberRemoveData = z.infer<typeof teamMemberRemoveDataSchema>
export type TeamRoleUpdateData = z.infer<typeof teamRoleUpdateDataSchema>
export type TeamPermissionOverrideSummary = z.infer<typeof teamPermissionOverrideSummarySchema>
export type TeamPermissionsData = z.infer<typeof teamPermissionsDataSchema>
export type TeamActivityItem = z.infer<typeof teamActivityItemSchema>
export type TeamActivityListData = z.infer<typeof teamActivityListDataSchema>
