import { BffError } from '@/lib/api/bff-client'

import type { TeamActivityItem, TeamPermission } from '../schemas/team.schema'

const ERROR_MESSAGES: Record<string, string> = {
  MEMBER_ALREADY_EXISTS: 'This email already belongs to an active member in this workspace.',
  INVITATION_CONFLICT:
    'A pending invitation already exists for this email. Revoke it before sending a new one.',
  INVITATION_UNAVAILABLE: 'This invitation is invalid, expired, or has already been processed.',
  ACCOUNT_OWNERSHIP_CONFLICT:
    'The sole active workspace owner cannot be removed or demoted. Transfer ownership first.',
  ACTIVE_WORK_UNASSIGNED:
    'This member still holds active jobs. Choose another active teammate to take them over first.',
  VERSION_CONFLICT: 'Workspace or invitation data changed. Refresh the page and try again.',
  FORBIDDEN: 'You do not have permission to perform this action.',
  EXECUTION_CONFLICT: 'This action conflicts with the current record state.',
  IDEMPOTENCY_CONFLICT:
    'A duplicate request with different details was detected. Refresh and try again.',
  VALIDATION_ERROR: 'The submitted data is invalid. Check your entries and try again.',
  WORKSPACE_UNAVAILABLE: 'This workspace is unavailable or your access has been revoked.',
  NOT_FOUND: 'The requested record could not be found.',
  UNAUTHORIZED: 'Your session has expired. Please sign in again.',
  UNAUTHENTICATED: 'Your session has expired. Please sign in again.',
}

export const TEAM_ROLE_LABELS: Record<string, string> = {
  owner: 'Owner',
  admin: 'Admin',
  manager: 'Manager',
  staff: 'Staff',
  approver: 'Approver',
  viewer: 'Viewer',
}

export const TEAM_MEMBER_STATUS_LABELS: Record<string, string> = {
  active: 'Active',
  revoked: 'Revoked',
}

export const TEAM_INVITATION_STATUS_LABELS: Record<string, string> = {
  pending: 'Pending',
  accepted: 'Accepted',
  rejected: 'Declined',
  revoked: 'Revoked',
  expired: 'Expired',
}

export const TEAM_PERMISSION_INFO: Record<TeamPermission, { label: string; description: string }> =
  {
    'team:use': {
      label: 'Team area access flag',
      description: 'Marks roles with standard team-governance access.',
    },
    'team:invite': {
      label: 'Manage invitations',
      description: 'Create new invitations, inspect history, and revoke pending invites.',
    },
    'team:manage_members': {
      label: 'Remove members',
      description: 'Revoke member access and reassign their active jobs.',
    },
    'team:manage_roles': {
      label: 'Change member roles',
      description: 'Promote or demote non-privileged team members.',
    },
    'team:manage_permissions': {
      label: 'Edit permission overrides',
      description: 'Reserved exclusively for workspace owners.',
    },
    'team:view_activity': {
      label: 'View members and activity',
      description: 'See the active member directory and governance audit log.',
    },
    'workspace:use': {
      label: 'Access workspace',
      description: 'Switch into and work inside this business workspace.',
    },
    'workspace:configure': {
      label: 'Configure workspace',
      description: 'Update business profile, timezone, currency, and branches.',
    },
    'jobs:read': {
      label: 'View jobs',
      description: 'Read workflow jobs and execution status updates.',
    },
    'jobs:write': {
      label: 'Run and edit jobs',
      description: 'Create jobs and receive reassigned active work.',
    },
    'approvals:review': {
      label: 'Review approvals',
      description: 'Inspect proposed actions waiting for human review.',
    },
    'approvals:decide': {
      label: 'Approve or reject actions',
      description: 'Make final decisions on automation approval requests.',
    },
    'policies:manage': {
      label: 'Manage automation policies',
      description: 'Create and activate policy thresholds and revisions.',
    },
    'audit:read': {
      label: 'Read audit records',
      description: 'Inspect workspace-wide compliance and action history.',
    },
  }

export function formatTeamError(error: unknown, fallback: string): string {
  if (error instanceof BffError) {
    const mapped = ERROR_MESSAGES[error.code]
    if (mapped) return mapped
    if (error.message.trim().length > 0) return error.message
  }
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function formatRoleLabel(role: string): string {
  return TEAM_ROLE_LABELS[role] ?? role
}

export function formatMemberStatusLabel(status: string): string {
  return TEAM_MEMBER_STATUS_LABELS[status] ?? status
}

export function formatInvitationStatusLabel(status: string): string {
  return TEAM_INVITATION_STATUS_LABELS[status] ?? status
}

export function formatTeamTimestamp(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function readDetailString(details: Record<string, unknown> | null, key: string): string | null {
  const value = details?.[key]
  return typeof value === 'string' && value.trim().length > 0 ? value : null
}

function readDetailNumber(details: Record<string, unknown> | null, key: string): number | null {
  const value = details?.[key]
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

export function formatActivityLabel(action: string): string {
  switch (action) {
    case 'team.invited.v1':
      return 'Invitation created'
    case 'team.invitation_revoked.v1':
      return 'Invitation revoked'
    case 'team.invitation_accepted.v1':
      return 'Invitation accepted'
    case 'team.invitation_rejected.v1':
      return 'Invitation declined'
    case 'team.role_updated.v1':
      return 'Role updated'
    case 'team.permission_updated.v1':
      return 'Permission updated'
    case 'team.member_removed.v1':
      return 'Member removed'
    default:
      return action
  }
}

export function formatActivitySummary(item: TeamActivityItem): string {
  const details = item.details ?? null
  const email = readDetailString(details, 'email')
  const role = readDetailString(details, 'role')
  const previousRole = readDetailString(details, 'previous_role')
  const permission = readDetailString(details, 'permission')
  const granted = details?.granted
  const reassignedCount = readDetailNumber(details, 'reassigned_jobs_count')
  const revokedSessions = readDetailNumber(details, 'revoked_sessions_count')

  switch (item.action) {
    case 'team.invited.v1':
      return `Invited ${email ?? 'a user'} as ${formatRoleLabel(role ?? 'staff')}.`
    case 'team.invitation_revoked.v1':
      return `Revoked the pending invitation for ${email ?? 'a user'}.`
    case 'team.invitation_accepted.v1':
      return `Accepted an invitation and joined as ${formatRoleLabel(role ?? 'staff')}.`
    case 'team.invitation_rejected.v1':
      return `Declined the invitation for ${email ?? 'a user'}.`
    case 'team.role_updated.v1':
      return previousRole && role
        ? `Changed role from ${formatRoleLabel(previousRole)} to ${formatRoleLabel(role)}.`
        : `Updated member role to ${formatRoleLabel(role ?? 'staff')}.`
    case 'team.permission_updated.v1':
      if (permission && typeof granted === 'boolean') {
        const permLabel = TEAM_PERMISSION_INFO[permission as TeamPermission]?.label ?? permission
        return `${granted ? 'Allowed' : 'Denied'} "${permLabel}" for ${formatRoleLabel(role ?? 'staff')}.`
      }
      return 'Updated a workspace role permission override.'
    case 'team.member_removed.v1': {
      const parts: string[] = ['Removed a member from the workspace']
      if (reassignedCount !== null && reassignedCount > 0) {
        parts.push(`reassigned ${reassignedCount} active job${reassignedCount === 1 ? '' : 's'}`)
      }
      if (revokedSessions !== null) {
        parts.push(`revoked ${revokedSessions} session${revokedSessions === 1 ? '' : 's'}`)
      }
      return `${parts.join(', ')}.`
    }
    default:
      return `${item.resource_type} updated.`
  }
}
