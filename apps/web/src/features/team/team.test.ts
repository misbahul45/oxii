import { afterEach, describe, expect, it, vi } from 'vitest'

const bffRequestMock = vi.hoisted(() => vi.fn())

vi.mock('@/lib/api/bff-client', () => ({
  bffRequest: bffRequestMock,
  BffError: class BffError extends Error {
    readonly status: number
    readonly code: string
    constructor(input: { status: number; code: string; message: string }) {
      super(input.message)
      this.name = 'BffError'
      this.status = input.status
      this.code = input.code
    }
  },
}))

import { BffError } from '@/lib/api/bff-client'

import {
  acceptTeamInvitation,
  getTeamPermissions,
  inviteTeamMember,
  listTeamActivity,
  listTeamInvitations,
  listTeamMembers,
  rejectTeamInvitation,
  removeTeamMember,
  revokeTeamInvitation,
  updateTeamMemberRole,
  updateTeamPermission,
} from './api/team.api'
import {
  TEAM_PERMISSION_INFO,
  formatActivityLabel,
  formatActivitySummary,
  formatInvitationStatusLabel,
  formatMemberStatusLabel,
  formatRoleLabel,
  formatTeamError,
  formatTeamTimestamp,
} from './lib/team-format'
import {
  TEAM_ALL_PERMISSIONS,
  TEAM_INVITABLE_ROLES,
  TEAM_INVITATION_STATUSES,
  teamActivityItemSchema,
  teamActivityListDataSchema,
  teamEmailSchema,
  teamIdSchema,
  teamInvitableRoleSchema,
  teamInvitationDecisionDataSchema,
  teamInvitationListDataSchema,
  teamInvitationStatusSchema,
  teamInvitationSummarySchema,
  teamInvitationsQuerySchema,
  teamInviteBodySchema,
  teamInviteDataSchema,
  teamListQuerySchema,
  teamMemberListDataSchema,
  teamMemberRemoveDataSchema,
  teamMemberSummarySchema,
  teamPermissionOverrideSummarySchema,
  teamPermissionSchema,
  teamPermissionUpdateBodySchema,
  teamPermissionsDataSchema,
  teamReasonSchema,
  teamRemoveMemberBodySchema,
  teamRevokeBodySchema,
  teamRoleUpdateBodySchema,
  teamRoleUpdateDataSchema,
  teamTokenBodySchema,
  teamTokenSchema,
} from './schemas/team.schema'

const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const USER_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'
const ASSIGNEE_ID = '3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e6f'
const MEMBER_ID = '4d5e6f7a-8b9c-4d0e-9f1a-2b3c4d5e6f7a'
const INVITATION_ID = '5e6f7a8b-9c0d-4e1f-a2b3-3c4d5e6f7a8b'
const ACTIVITY_ID = '6f7a8b9c-0d1e-4f2a-b3c4-4d5e6f7a8b9c'
const IDEMPOTENCY_KEY = '7a8b9c0d-1e2f-4a3b-8c4d-5e6f7a8b9c0d'
const VALID_TOKEN = 't'.repeat(32)
const TIMESTAMP = '2026-12-30T08:00:00Z'

const SAMPLE_INVITATION = {
  id: INVITATION_ID,
  tenant_id: TENANT_ID,
  email: 'new@oxii.local',
  role: 'staff',
  permissions: ['jobs:read'],
  status: 'pending',
  version: 1,
  invited_by_user_id: USER_ID,
  expires_at: '2027-01-02T08:00:00Z',
  accepted_at: null,
  revoked_at: null,
  created_at: TIMESTAMP,
}

const SAMPLE_MEMBER = {
  member_id: MEMBER_ID,
  user_id: USER_ID,
  email: 'staff@oxii.local',
  role: 'staff',
  status: 'active',
  effective_permissions: ['workspace:use', 'jobs:read', 'jobs:write'],
  active_jobs_count: 2,
  created_at: TIMESTAMP,
}

const SAMPLE_PERMISSIONS = {
  defaults: {
    owner: [...TEAM_ALL_PERMISSIONS],
    staff: ['workspace:use', 'jobs:read', 'jobs:write'],
  },
  overrides: [
    {
      role: 'staff',
      permission: 'audit:read',
      granted: true,
      version: 1,
      updated_at: TIMESTAMP,
    },
  ],
  effective: {
    owner: [...TEAM_ALL_PERMISSIONS],
    staff: ['workspace:use', 'jobs:read', 'jobs:write', 'audit:read'],
  },
}

const SAMPLE_ACTIVITY = {
  id: ACTIVITY_ID,
  action: 'team.invited.v1',
  resource_type: 'team_invitation',
  resource_id: INVITATION_ID,
  actor_user_id: USER_ID,
  details: { email: 'new@oxii.local', role: 'staff' },
  created_at: TIMESTAMP,
}

afterEach(() => {
  bffRequestMock.mockReset()
})

describe('team primitive and query schemas', () => {
  it('validates ids, roles, permissions, and invitation statuses', () => {
    expect(teamIdSchema.safeParse(MEMBER_ID).success).toBe(true)
    expect(teamIdSchema.safeParse('not-a-uuid').success).toBe(false)

    for (const role of TEAM_INVITABLE_ROLES) {
      expect(teamInvitableRoleSchema.safeParse(role).success).toBe(true)
    }
    expect(teamInvitableRoleSchema.safeParse('owner').success).toBe(false)
    expect(teamInvitableRoleSchema.safeParse('superadmin').success).toBe(false)

    for (const permission of TEAM_ALL_PERMISSIONS) {
      expect(teamPermissionSchema.safeParse(permission).success).toBe(true)
    }
    expect(teamPermissionSchema.safeParse('system:root').success).toBe(false)

    for (const status of TEAM_INVITATION_STATUSES) {
      expect(teamInvitationStatusSchema.safeParse(status).success).toBe(true)
    }
    expect(teamInvitationStatusSchema.safeParse('draft').success).toBe(false)
  })

  it('normalizes valid emails and enforces bounds on email, reason, and token', () => {
    expect(teamEmailSchema.parse('  Alice.Dev@OXII.Local  ')).toBe('alice.dev@oxii.local')
    for (const bad of [
      '',
      '   ',
      'invalid',
      'a@b',
      'a b@example.com',
      `${'a'.repeat(315)}@b.com`,
    ]) {
      expect(teamEmailSchema.safeParse(bad).success).toBe(false)
    }

    expect(teamReasonSchema.parse('  Offboarding  ')).toBe('Offboarding')
    expect(teamReasonSchema.safeParse('r'.repeat(500)).success).toBe(true)
    expect(teamReasonSchema.safeParse('r'.repeat(501)).success).toBe(false)

    expect(teamTokenSchema.parse(`  ${'x'.repeat(16)}  `)).toBe('x'.repeat(16))
    expect(teamTokenSchema.safeParse('x'.repeat(256)).success).toBe(true)
    expect(teamTokenSchema.safeParse('x'.repeat(15)).success).toBe(false)
    expect(teamTokenSchema.safeParse('x'.repeat(257)).success).toBe(false)
  })

  it('validates list and invitation query schemas strictly', () => {
    expect(teamListQuerySchema.parse({})).toEqual({ limit: 20, offset: 0 })
    expect(teamListQuerySchema.parse({ limit: '1', offset: '0' })).toEqual({ limit: 1, offset: 0 })
    expect(teamListQuerySchema.parse({ limit: '100', offset: '5' })).toEqual({
      limit: 100,
      offset: 5,
    })
    expect(teamListQuerySchema.safeParse({ limit: 0 }).success).toBe(false)
    expect(teamListQuerySchema.safeParse({ limit: 101 }).success).toBe(false)
    expect(teamListQuerySchema.safeParse({ offset: -1 }).success).toBe(false)
    expect(teamListQuerySchema.safeParse({ tenant_id: TENANT_ID }).success).toBe(false)

    expect(teamInvitationsQuerySchema.parse({ status: 'pending' })).toEqual({
      limit: 20,
      offset: 0,
      status: 'pending',
    })
    expect(teamInvitationsQuerySchema.safeParse({ status: 'unknown' }).success).toBe(false)
    expect(teamInvitationsQuerySchema.safeParse({ status: 'pending', extra: 'no' }).success).toBe(
      false,
    )
  })
})

describe('team request body schemas', () => {
  it('validates invite bodies, forbids owner escalation, and rejects extra keys', () => {
    const parsed = teamInviteBodySchema.parse({
      email: '  New@OXII.Local ',
      role: 'manager',
      expires_in_hours: 1,
      reason: 'r'.repeat(500),
    })
    expect(parsed.email).toBe('new@oxii.local')
    expect(teamInviteBodySchema.safeParse({ email: 'a@b.com', role: 'staff' }).success).toBe(true)
    expect(
      teamInviteBodySchema.safeParse({ email: 'a@b.com', role: 'staff', expires_in_hours: 336 })
        .success,
    ).toBe(true)
    expect(teamInviteBodySchema.safeParse({ email: 'a@b.com', role: 'owner' }).success).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({ email: 'a@b.com', role: 'staff', expires_in_hours: 0 })
        .success,
    ).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({ email: 'a@b.com', role: 'staff', expires_in_hours: 337 })
        .success,
    ).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({ email: 'a@b.com', role: 'staff', reason: 'r'.repeat(501) })
        .success,
    ).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({
        email: 'a@b.com',
        role: 'staff',
        permissions: ['jobs:read'],
      }).success,
    ).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({
        email: 'a@b.com',
        role: 'staff',
        tenant_id: TENANT_ID,
      }).success,
    ).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({
        email: 'a@b.com',
        role: 'staff',
        status: 'accepted',
      }).success,
    ).toBe(false)
    expect(
      teamInviteBodySchema.safeParse({
        email: 'a@b.com',
        role: 'staff',
        token_hash: '0'.repeat(64),
      }).success,
    ).toBe(false)
  })

  it('validates revoke, token, role update, remove, and permission update schemas strictly', () => {
    expect(teamRevokeBodySchema.safeParse({ expected_version: 1 }).success).toBe(true)
    expect(teamRevokeBodySchema.safeParse({ expected_version: 0 }).success).toBe(false)
    expect(teamRevokeBodySchema.safeParse({ expected_version: 1, status: 'revoked' }).success).toBe(
      false,
    )

    expect(teamTokenBodySchema.safeParse({ token: VALID_TOKEN }).success).toBe(true)
    expect(teamTokenBodySchema.safeParse({ token: 'short' }).success).toBe(false)
    expect(
      teamTokenBodySchema.safeParse({ token: VALID_TOKEN, tenant_id: TENANT_ID }).success,
    ).toBe(false)

    expect(
      teamRoleUpdateBodySchema.safeParse({ role: 'approver', expected_version: 2 }).success,
    ).toBe(true)
    expect(teamRoleUpdateBodySchema.safeParse({ role: 'owner', expected_version: 2 }).success).toBe(
      false,
    )
    expect(teamRoleUpdateBodySchema.safeParse({ role: 'staff', expected_version: 0 }).success).toBe(
      false,
    )
    expect(
      teamRoleUpdateBodySchema.safeParse({ role: 'staff', expected_version: 1, user_id: USER_ID })
        .success,
    ).toBe(false)

    expect(
      teamRemoveMemberBodySchema.safeParse({
        expected_version: 1,
        reassign_to_user_id: ASSIGNEE_ID,
        reason: 'Moving team',
      }).success,
    ).toBe(true)
    expect(teamRemoveMemberBodySchema.safeParse({ expected_version: 0 }).success).toBe(false)
    expect(
      teamRemoveMemberBodySchema.safeParse({
        expected_version: 1,
        reassign_to_user_id: 'invalid-uuid',
      }).success,
    ).toBe(false)
    expect(
      teamRemoveMemberBodySchema.safeParse({
        expected_version: 1,
        role: 'viewer',
      }).success,
    ).toBe(false)

    expect(
      teamPermissionUpdateBodySchema.safeParse({
        role: 'staff',
        permission: '  audit:read  ',
        granted: true,
      }).success,
    ).toBe(true)
    expect(
      teamPermissionUpdateBodySchema.safeParse({
        role: 'staff',
        permission: 'team:manage_permissions',
        granted: true,
      }).success,
    ).toBe(false)
    expect(
      teamPermissionUpdateBodySchema.safeParse({
        role: 'owner',
        permission: 'audit:read',
        granted: false,
      }).success,
    ).toBe(false)
    expect(
      teamPermissionUpdateBodySchema.safeParse({
        role: 'staff',
        permission: 'invalid:perm',
        granted: true,
      }).success,
    ).toBe(false)
    expect(
      teamPermissionUpdateBodySchema.safeParse({
        role: 'staff',
        permission: 'audit:read',
        granted: true,
        tenant_id: TENANT_ID,
      }).success,
    ).toBe(false)
  })
})

describe('team response schemas', () => {
  it('validates all team response data shapes', () => {
    expect(teamInvitationSummarySchema.safeParse(SAMPLE_INVITATION).success).toBe(true)
    expect(
      teamInviteDataSchema.safeParse({
        status: 'invited',
        invitation: SAMPLE_INVITATION,
        event_type: 'team.invited.v1',
        invite_token: VALID_TOKEN,
      }).success,
    ).toBe(true)
    expect(
      teamInvitationListDataSchema.safeParse({
        items: [SAMPLE_INVITATION],
        total: 1,
        limit: 20,
        offset: 0,
      }).success,
    ).toBe(true)
    expect(
      teamInvitationDecisionDataSchema.safeParse({
        status: 'accepted',
        invitation: { ...SAMPLE_INVITATION, status: 'accepted', version: 2 },
        membership_id: MEMBER_ID,
        event_type: 'team.invitation_accepted.v1',
      }).success,
    ).toBe(true)
    expect(teamMemberSummarySchema.safeParse(SAMPLE_MEMBER).success).toBe(true)
    expect(
      teamMemberListDataSchema.safeParse({
        items: [SAMPLE_MEMBER],
        total: 1,
        limit: 20,
        offset: 0,
      }).success,
    ).toBe(true)
    expect(
      teamMemberRemoveDataSchema.safeParse({
        member_id: MEMBER_ID,
        user_id: USER_ID,
        status: 'revoked',
        reassigned_jobs_count: 2,
        revoked_sessions_count: 1,
        version: 2,
        event_type: 'team.member_removed.v1',
      }).success,
    ).toBe(true)
    expect(
      teamRoleUpdateDataSchema.safeParse({
        member_id: MEMBER_ID,
        user_id: USER_ID,
        role: 'manager',
        effective_permissions: ['workspace:use', 'jobs:read'],
        version: 2,
        event_type: 'team.role_updated.v1',
      }).success,
    ).toBe(true)
    expect(
      teamPermissionOverrideSummarySchema.safeParse(SAMPLE_PERMISSIONS.overrides[0]).success,
    ).toBe(true)
    expect(teamPermissionsDataSchema.safeParse(SAMPLE_PERMISSIONS).success).toBe(true)
    expect(teamActivityItemSchema.safeParse(SAMPLE_ACTIVITY).success).toBe(true)
    expect(
      teamActivityListDataSchema.safeParse({
        items: [SAMPLE_ACTIVITY],
        total: 1,
        limit: 20,
        offset: 0,
      }).success,
    ).toBe(true)
  })
})

describe('team api client', () => {
  it('calls invite, list, revoke, accept, and reject invitation endpoints accurately', async () => {
    bffRequestMock.mockResolvedValueOnce({
      status: 'invited',
      invitation: SAMPLE_INVITATION,
      event_type: 'team.invited.v1',
      invite_token: VALID_TOKEN,
    })
    const invited = await inviteTeamMember(
      {
        email: '  New@OXII.Local ',
        role: 'staff',
        expires_in_hours: 72,
      },
      IDEMPOTENCY_KEY,
    )
    expect(invited.invitation.email).toBe('new@oxii.local')
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/requests', {
      method: 'POST',
      body: {
        email: 'new@oxii.local',
        role: 'staff',
        expires_in_hours: 72,
      },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce({
      items: [SAMPLE_INVITATION],
      total: 1,
      limit: 10,
      offset: 5,
    })
    await listTeamInvitations({ limit: 10, offset: 5, status: 'pending' })
    expect(bffRequestMock).toHaveBeenLastCalledWith(
      '/bff/team/invitations?limit=10&offset=5&status=pending',
      { method: 'GET', redirectOnUnauthorized: true },
    )

    bffRequestMock.mockResolvedValueOnce({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    })
    await listTeamInvitations()
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/invitations', {
      method: 'GET',
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce({
      status: 'revoked',
      invitation: { ...SAMPLE_INVITATION, status: 'revoked', version: 2 },
      event_type: 'team.invitation_revoked.v1',
    })
    await revokeTeamInvitation(INVITATION_ID, { expected_version: 1 }, IDEMPOTENCY_KEY)
    expect(bffRequestMock).toHaveBeenLastCalledWith(
      `/bff/team/invitations/${INVITATION_ID}/revoke`,
      {
        method: 'POST',
        body: { expected_version: 1 },
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
        redirectOnUnauthorized: true,
      },
    )

    bffRequestMock.mockResolvedValueOnce({
      status: 'accepted',
      invitation: { ...SAMPLE_INVITATION, status: 'accepted', version: 2 },
      membership_id: MEMBER_ID,
      event_type: 'team.invitation_accepted.v1',
    })
    await acceptTeamInvitation({ token: VALID_TOKEN }, IDEMPOTENCY_KEY)
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/invitations/accept', {
      method: 'POST',
      body: { token: VALID_TOKEN },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce({
      status: 'rejected',
      invitation: { ...SAMPLE_INVITATION, status: 'rejected', version: 2 },
      event_type: 'team.invitation_rejected.v1',
    })
    await rejectTeamInvitation({ token: VALID_TOKEN }, IDEMPOTENCY_KEY)
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/invitations/reject', {
      method: 'POST',
      body: { token: VALID_TOKEN },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })
  })

  it('calls members, role, remove, permissions, and activity endpoints accurately', async () => {
    bffRequestMock.mockResolvedValueOnce({
      items: [SAMPLE_MEMBER],
      total: 1,
      limit: 50,
      offset: 0,
    })
    await listTeamMembers({ limit: 50, offset: 0 })
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/members?limit=50&offset=0', {
      method: 'GET',
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce({
      member_id: MEMBER_ID,
      user_id: USER_ID,
      role: 'manager',
      effective_permissions: ['workspace:use'],
      version: 2,
      event_type: 'team.role_updated.v1',
    })
    await updateTeamMemberRole(MEMBER_ID, { role: 'manager', expected_version: 1 }, IDEMPOTENCY_KEY)
    expect(bffRequestMock).toHaveBeenLastCalledWith(`/bff/team/members/${MEMBER_ID}/role`, {
      method: 'PATCH',
      body: { role: 'manager', expected_version: 1 },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce({
      member_id: MEMBER_ID,
      user_id: USER_ID,
      status: 'revoked',
      reassigned_jobs_count: 2,
      revoked_sessions_count: 1,
      version: 3,
      event_type: 'team.member_removed.v1',
    })
    await removeTeamMember(
      MEMBER_ID,
      { expected_version: 2, reassign_to_user_id: ASSIGNEE_ID, reason: 'Moved' },
      IDEMPOTENCY_KEY,
    )
    expect(bffRequestMock).toHaveBeenLastCalledWith(`/bff/team/members/${MEMBER_ID}/remove`, {
      method: 'POST',
      body: { expected_version: 2, reassign_to_user_id: ASSIGNEE_ID, reason: 'Moved' },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce(SAMPLE_PERMISSIONS)
    await getTeamPermissions()
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/permissions', {
      method: 'GET',
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce(SAMPLE_PERMISSIONS)
    await updateTeamPermission(
      { role: 'staff', permission: 'audit:read', granted: true },
      IDEMPOTENCY_KEY,
    )
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/permissions', {
      method: 'PATCH',
      body: { role: 'staff', permission: 'audit:read', granted: true },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })

    bffRequestMock.mockResolvedValueOnce({
      items: [SAMPLE_ACTIVITY],
      total: 1,
      limit: 20,
      offset: 10,
    })
    await listTeamActivity({ limit: 20, offset: 10 })
    expect(bffRequestMock).toHaveBeenLastCalledWith('/bff/team/activity?limit=20&offset=10', {
      method: 'GET',
      redirectOnUnauthorized: true,
    })
  })

  it('rejects invalid path UUIDs before calling bffRequest and propagates BffError', async () => {
    await expect(
      revokeTeamInvitation('bad-id', { expected_version: 1 }, IDEMPOTENCY_KEY),
    ).rejects.toThrow()
    await expect(
      updateTeamMemberRole('bad-id', { role: 'staff', expected_version: 1 }, IDEMPOTENCY_KEY),
    ).rejects.toThrow()
    await expect(
      removeTeamMember('bad-id', { expected_version: 1 }, IDEMPOTENCY_KEY),
    ).rejects.toThrow()
    expect(bffRequestMock).not.toHaveBeenCalled()

    bffRequestMock.mockRejectedValueOnce(
      new BffError({
        status: 409,
        code: 'MEMBER_ALREADY_EXISTS',
        message: 'Already a member',
      }),
    )
    await expect(
      inviteTeamMember(
        { email: 'dup@oxii.local', role: 'staff', expires_in_hours: 72 },
        IDEMPOTENCY_KEY,
      ),
    ).rejects.toMatchObject({ status: 409, code: 'MEMBER_ALREADY_EXISTS' })

    bffRequestMock.mockRejectedValueOnce(
      new BffError({
        status: 409,
        code: 'ACTIVE_WORK_UNASSIGNED',
        message: 'Reassign first',
      }),
    )
    await expect(
      removeTeamMember(MEMBER_ID, { expected_version: 1 }, IDEMPOTENCY_KEY),
    ).rejects.toMatchObject({ status: 409, code: 'ACTIVE_WORK_UNASSIGNED' })
  })
})

describe('team format helpers', () => {
  it('maps every known error code to Bahasa Indonesia and falls back cleanly', () => {
    const cases: Array<[string, RegExp]> = [
      ['MEMBER_ALREADY_EXISTS', /anggota aktif/i],
      ['INVITATION_CONFLICT', /undangan tertunda/i],
      ['INVITATION_UNAVAILABLE', /kedaluwarsa|ditutup/i],
      ['ACCOUNT_OWNERSHIP_CONFLICT', /kepemilikan bisnis/i],
      ['ACTIVE_WORK_UNASSIGNED', /tugas aktif/i],
      ['VERSION_CONFLICT', /muat ulang/i],
      ['FORBIDDEN', /akses ditolak/i],
      ['EXECUTION_CONFLICT', /bertentangan/i],
      ['IDEMPOTENCY_CONFLICT', /permintaan duplikat/i],
      ['VALIDATION_ERROR', /tidak valid/i],
      ['WORKSPACE_UNAVAILABLE', /dipensiunkan|bisnis tunggal/i],
      ['NOT_FOUND', /tidak ditemukan/i],
      ['UNAUTHORIZED', /sesi anda telah berakhir/i],
      ['UNAUTHENTICATED', /sesi anda telah berakhir/i],
    ]
    for (const [code, pattern] of cases) {
      const error = new BffError({ status: 409, code, message: 'raw backend text' })
      expect(formatTeamError(error, 'fallback')).toMatch(pattern)
    }

    expect(
      formatTeamError(
        new BffError({ status: 500, code: 'UNKNOWN_CODE', message: 'Raw server text' }),
        'fallback',
      ),
    ).toBe('fallback')
    expect(formatTeamError(new Error('Boom'), 'fallback')).toBe('fallback')
    expect(formatTeamError('non-error', 'fallback')).toBe('fallback')
  })

  it('formats Bahasa Indonesia role labels, status labels, activity summaries, and timestamps', () => {
    expect(formatRoleLabel('owner')).toBe('Pemilik')
    expect(formatRoleLabel('admin')).toBe('Admin')
    expect(formatRoleLabel('manager')).toBe('Manajer')
    expect(formatRoleLabel('staff')).toBe('Staf')
    expect(formatRoleLabel('approver')).toBe('Penyetuju')
    expect(formatRoleLabel('viewer')).toBe('Pengamat')
    expect(formatRoleLabel('user')).toBe('Pemilik bisnis')
    expect(formatRoleLabel('custom_role')).toBe('Anggota')

    expect(formatMemberStatusLabel('active')).toBe('Aktif')
    expect(formatMemberStatusLabel('revoked')).toBe('Dicabut')
    expect(formatMemberStatusLabel('other')).toBe('Tidak diketahui')

    expect(formatInvitationStatusLabel('pending')).toBe('Menunggu')
    expect(formatInvitationStatusLabel('accepted')).toBe('Diterima')
    expect(formatInvitationStatusLabel('rejected')).toBe('Ditolak')
    expect(formatInvitationStatusLabel('revoked')).toBe('Dicabut')
    expect(formatInvitationStatusLabel('expired')).toBe('Kedaluwarsa')
    expect(formatInvitationStatusLabel('other')).toBe('Tidak diketahui')
    expect(formatRoleLabel('__proto__')).toBe('Anggota')
    expect(formatRoleLabel('toString')).toBe('Anggota')

    for (const permission of TEAM_ALL_PERMISSIONS) {
      expect(TEAM_PERMISSION_INFO[permission].label.length).toBeGreaterThan(2)
      expect(TEAM_PERMISSION_INFO[permission].description.length).toBeGreaterThan(5)
    }

    expect(formatActivityLabel('team.invited.v1')).toBe('Undangan dikirim')
    expect(formatActivityLabel('team.invitation_revoked.v1')).toBe('Undangan dicabut')
    expect(formatActivityLabel('team.invitation_accepted.v1')).toBe('Undangan diterima')
    expect(formatActivityLabel('team.invitation_rejected.v1')).toBe('Undangan ditolak')
    expect(formatActivityLabel('team.role_updated.v1')).toBe('Peran anggota diperbarui')
    expect(formatActivityLabel('team.member_role_updated.v1')).toBe('Peran anggota diperbarui')
    expect(formatActivityLabel('team.permission_updated.v1')).toBe('Izin peran diperbarui')
    expect(formatActivityLabel('team.member_removed.v1')).toBe('Anggota dihapus')
    expect(formatActivityLabel('team.unknown.v9')).toBe('Aktivitas tim tercatat')
    expect(formatActivitySummary(SAMPLE_ACTIVITY)).toBe('Mengundang new@oxii.local sebagai Staf.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.invitation_revoked.v1',
        details: { email: 'old@oxii.local' },
      }),
    ).toBe('Mencabut undangan tertunda untuk old@oxii.local.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.invitation_accepted.v1',
        details: { role: 'manager' },
      }),
    ).toBe('Undangan diterima dengan peran Manajer.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.invitation_rejected.v1',
        details: null,
      }),
    ).toBe('Undangan kolaborasi ditolak.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.permission_updated.v1',
        details: { role: 'staff', permission: 'audit:read', granted: true },
      }),
    ).toBe('Mengizinkan "Baca catatan audit" untuk peran Staf.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.role_updated.v1',
        details: { previous_role: 'staff', role: 'manager' },
      }),
    ).toBe('Peran diubah dari Staf menjadi Manajer.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.member_removed.v1',
        details: { reassigned_jobs_count: 2, revoked_sessions_count: 1 },
      }),
    ).toBe('Anggota dihapus dari ruang usaha, 2 tugas aktif dialihkan, 1 sesi dicabut.')
    expect(
      formatActivitySummary({
        ...SAMPLE_ACTIVITY,
        action: 'team.unknown.v9',
        details: null,
      }),
    ).toBe('Undangan tim tercatat dalam arsip audit.')

    expect(formatTeamTimestamp('not-a-date')).toBe('not-a-date')
    expect(formatTeamTimestamp(TIMESTAMP)).not.toBe(TIMESTAMP)
    expect(formatTeamTimestamp(TIMESTAMP).length).toBeGreaterThan(4)
  })
})
