import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const workspaceHookMock = vi.hoisted(() => vi.fn())

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  WORKSPACE_QUERY_KEY: ['workspace'] as const,
  useCurrentWorkspace: workspaceHookMock,
}))

vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}))

vi.mock('../api/team.api', () => ({
  inviteTeamMember: vi.fn(),
  listTeamInvitations: vi.fn(),
  revokeTeamInvitation: vi.fn(),
  acceptTeamInvitation: vi.fn(),
  rejectTeamInvitation: vi.fn(),
  listTeamMembers: vi.fn(),
  updateTeamMemberRole: vi.fn(),
  removeTeamMember: vi.fn(),
  getTeamPermissions: vi.fn(),
  updateTeamPermission: vi.fn(),
  listTeamActivity: vi.fn(),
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
  updateTeamPermission,
} from '../api/team.api'
import { TEAM_ALL_PERMISSIONS } from '../schemas/team.schema'
import { InvitationRespondPage } from './invitation-respond-page'
import { MemberRemovePage } from './member-remove-page'
import { TeamPage } from './team-page'

const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const OWNER_USER_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'
const OWNER_MEMBER_ID = '3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e6f'
const STAFF_USER_ID = '4d5e6f7a-8b9c-4d0e-9f1a-2b3c4d5e6f7a'
const STAFF_MEMBER_ID = '5e6f7a8b-9c0d-4e1f-a2b3-3c4d5e6f7a8b'
const MANAGER_USER_ID = '6f7a8b9c-0d1e-4f2a-b3c4-4d5e6f7a8b9c'
const MANAGER_MEMBER_ID = '7a8b9c0d-1e2f-4a3b-8c4d-5e6f7a8b9c0d'
const INVITATION_ID = '8b9c0d1e-2f3a-4b4c-9d5e-6f7a8b9c0d1e'
const INVITATION_ID_2 = '9b9c0d1e-2f3a-4b4c-9d5e-6f7a8b9c0d1f'
const ACTIVITY_ID = '9c0d1e2f-3a4b-4c5d-ae6f-7a8b9c0d1e2f'
const DEV_TOKEN = 'dev-one-time-token-1234567890abcdef'
const DEV_TOKEN_2 = 'dev-one-time-token-second9876543210'

function makeWorkspace(role: string = 'owner', version: number = 3) {
  return {
    id: TENANT_ID,
    tenant_id: TENANT_ID,
    name: 'Toko Maju',
    slug: 'toko-maju',
    workspace_slug: 'toko-maju',
    status: 'active',
    version,
    membership_role: role,
    membership_status: 'active',
    currency: 'IDR',
    timezone: 'Asia/Jakarta',
    business_hours: {},
    branches: [],
  }
}

const MEMBERS = [
  {
    member_id: OWNER_MEMBER_ID,
    user_id: OWNER_USER_ID,
    email: 'owner@oxii.local',
    role: 'owner',
    status: 'active',
    effective_permissions: [...TEAM_ALL_PERMISSIONS],
    active_jobs_count: 0,
    created_at: '2026-12-01T08:00:00Z',
  },
  {
    member_id: STAFF_MEMBER_ID,
    user_id: STAFF_USER_ID,
    email: 'staff@oxii.local',
    role: 'staff',
    status: 'active',
    effective_permissions: ['workspace:use', 'jobs:read', 'jobs:write'],
    active_jobs_count: 2,
    created_at: '2026-12-02T08:00:00Z',
  },
  {
    member_id: MANAGER_MEMBER_ID,
    user_id: MANAGER_USER_ID,
    email: 'manager@oxii.local',
    role: 'manager',
    status: 'active',
    effective_permissions: ['workspace:use', 'jobs:read', 'jobs:write', 'team:view_activity'],
    active_jobs_count: 0,
    created_at: '2026-12-03T08:00:00Z',
  },
]

const PENDING_INVITATION = {
  id: INVITATION_ID,
  tenant_id: TENANT_ID,
  email: 'pending@oxii.local',
  role: 'staff',
  permissions: [],
  status: 'pending',
  version: 1,
  invited_by_user_id: OWNER_USER_ID,
  expires_at: '2027-01-05T08:00:00Z',
  accepted_at: null,
  revoked_at: null,
  created_at: '2026-12-30T08:00:00Z',
}

const PERMISSIONS_DATA = {
  defaults: {
    owner: [...TEAM_ALL_PERMISSIONS],
    admin: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:view_activity',
      'workspace:use',
    ],
    manager: ['workspace:use', 'jobs:read', 'jobs:write'],
    staff: ['workspace:use', 'jobs:read', 'jobs:write'],
    approver: ['workspace:use', 'jobs:read'],
    viewer: ['workspace:use', 'jobs:read'],
  },
  overrides: [
    {
      role: 'manager',
      permission: 'audit:read',
      granted: true,
      version: 1,
      updated_at: '2026-12-30T08:00:00Z',
    },
  ],
  effective: {
    owner: [...TEAM_ALL_PERMISSIONS],
    admin: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:view_activity',
      'workspace:use',
    ],
    manager: ['workspace:use', 'jobs:read', 'jobs:write', 'audit:read'],
    staff: ['workspace:use', 'jobs:read', 'jobs:write'],
    approver: ['workspace:use', 'jobs:read'],
    viewer: ['workspace:use', 'jobs:read'],
  },
}

const ACTIVITY_ITEM = {
  id: ACTIVITY_ID,
  action: 'team.invited.v1',
  resource_type: 'team_invitation',
  resource_id: INVITATION_ID,
  actor_user_id: OWNER_USER_ID,
  details: { email: 'pending@oxii.local', role: 'staff' },
  created_at: '2026-12-30T08:00:00Z',
}

function renderWithQuery(node: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(<QueryClientProvider client={queryClient}>{node}</QueryClientProvider>)
}

beforeAll(() => {
  if (!Element.prototype.hasPointerCapture) {
    Element.prototype.hasPointerCapture = () => false
  }
  if (!Element.prototype.setPointerCapture) {
    Element.prototype.setPointerCapture = () => {}
  }
  if (!Element.prototype.releasePointerCapture) {
    Element.prototype.releasePointerCapture = () => {}
  }
  if (!Element.prototype.scrollIntoView) {
    Element.prototype.scrollIntoView = () => {}
  }
  if (!globalThis.ResizeObserver) {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    }
  }
})

beforeEach(() => {
  workspaceHookMock.mockReturnValue({
    data: makeWorkspace('owner', 3),
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  })
  vi.mocked(listTeamMembers).mockResolvedValue({
    items: MEMBERS,
    total: MEMBERS.length,
    limit: 50,
    offset: 0,
  })
  vi.mocked(listTeamInvitations).mockResolvedValue({
    items: [PENDING_INVITATION],
    total: 1,
    limit: 50,
    offset: 0,
  })
  vi.mocked(getTeamPermissions).mockResolvedValue(PERMISSIONS_DATA)
  vi.mocked(listTeamActivity).mockResolvedValue({
    items: [ACTIVITY_ITEM],
    total: 1,
    limit: 50,
    offset: 0,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('TeamPage', () => {
  it('renders workspace context, members table, and invite form in English for owner', async () => {
    renderWithQuery(<TeamPage />)

    expect(await screen.findByRole('heading', { name: 'Team & Permissions' })).toBeTruthy()
    expect(screen.getByText('Toko Maju')).toBeTruthy()
    expect(screen.getByText('v3')).toBeTruthy()
    expect(screen.getByText('Invite team member')).toBeTruthy()
    const table = await screen.findByRole('table')
    expect(within(table).getByText('staff@oxii.local')).toBeTruthy()
    expect(within(table).getByText('manager@oxii.local')).toBeTruthy()
    expect(within(table).getAllByRole('link', { name: 'Remove' }).length).toBe(3)
    expect(screen.queryByText(/Tertunda/i)).toBeNull()
  })

  it('locks owner and admin rows when caller is admin', async () => {
    const membersWithAdmin = [
      ...MEMBERS,
      {
        member_id: 'a0b1c2d3-e4f5-4a6b-8c7d-9e0f1a2b3c4d',
        user_id: 'b1c2d3e4-f5a6-4b7c-9d8e-0f1a2b3c4d5e',
        email: 'admin@oxii.local',
        role: 'admin',
        status: 'active',
        effective_permissions: ['team:use', 'team:invite', 'workspace:use'],
        active_jobs_count: 0,
        created_at: '2026-12-04T08:00:00Z',
      },
    ]
    vi.mocked(listTeamMembers).mockResolvedValueOnce({
      items: membersWithAdmin,
      total: membersWithAdmin.length,
      limit: 50,
      offset: 0,
    })
    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('admin', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    renderWithQuery(<TeamPage />)

    const table = await screen.findByRole('table')
    expect(within(table).getByText('owner@oxii.local')).toBeTruthy()
    expect(within(table).getByText('admin@oxii.local')).toBeTruthy()
    expect(within(table).getAllByText('Locked').length).toBe(2)
    expect(within(table).getAllByRole('link', { name: 'Remove' }).length).toBe(2)
  })

  it('shows workspace loading and error retry states', async () => {
    const refetch = vi.fn()
    workspaceHookMock.mockReturnValueOnce({
      data: undefined,
      isLoading: true,
      error: null,
      refetch,
    })
    const { unmount } = renderWithQuery(<TeamPage />)
    expect(screen.getByRole('status').textContent).toContain('Loading team management')
    unmount()

    workspaceHookMock.mockReturnValueOnce({
      data: undefined,
      isLoading: false,
      error: new BffError({ status: 500, code: 'INTERNAL_ERROR', message: 'Server down' }),
      refetch,
    })
    renderWithQuery(<TeamPage />)
    expect(await screen.findByText('Unable to load workspace context')).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(refetch).toHaveBeenCalledTimes(1)
  })

  it('hides invite card for non-admin non-owner roles', async () => {
    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('manager', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    renderWithQuery(<TeamPage />)

    expect(await screen.findByRole('heading', { name: 'Team & Permissions' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Create invitation' })).toBeNull()
  })

  it('hides restricted tabs and avoids unauthorized fetches for staff', async () => {
    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('staff', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    renderWithQuery(<TeamPage />)

    expect(await screen.findByRole('heading', { name: 'Team & Permissions' })).toBeTruthy()
    expect(screen.queryByRole('tab', { name: 'Members' })).toBeNull()
    expect(screen.queryByRole('tab', { name: 'Invitations' })).toBeNull()
    expect(screen.queryByRole('tab', { name: 'Activity' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Remove member' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Create invitation' })).toBeNull()
    expect(screen.getByRole('tab', { name: 'Role permissions' })).toBeTruthy()
    expect(listTeamMembers).not.toHaveBeenCalled()
    expect(listTeamInvitations).not.toHaveBeenCalled()
    expect(listTeamActivity).not.toHaveBeenCalled()
  })

  it('enables invite card and invitations tab when manager has custom team:invite override', async () => {
    vi.mocked(getTeamPermissions).mockResolvedValueOnce({
      ...PERMISSIONS_DATA,
      effective: {
        ...PERMISSIONS_DATA.effective,
        manager: ['workspace:use', 'jobs:read', 'jobs:write', 'team:invite'],
      },
    })
    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('manager', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    renderWithQuery(<TeamPage />)

    expect(await screen.findByRole('button', { name: 'Create invitation' })).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Invitations' })).toBeTruthy()
    expect(screen.queryByRole('tab', { name: 'Members' })).toBeNull()
  })

  it('keeps prior one-time tokens visible across multiple invites and failed attempts', async () => {
    const user = userEvent.setup()
    vi.mocked(inviteTeamMember)
      .mockResolvedValueOnce({
        status: 'invited',
        invitation: { ...PENDING_INVITATION, id: INVITATION_ID, email: 'first@oxii.local' },
        event_type: 'team.invited.v1',
        invite_token: DEV_TOKEN,
      })
      .mockResolvedValueOnce({
        status: 'invited',
        invitation: { ...PENDING_INVITATION, id: INVITATION_ID_2, email: 'second@oxii.local' },
        event_type: 'team.invited.v1',
        invite_token: DEV_TOKEN_2,
      })
      .mockRejectedValueOnce(
        new BffError({
          status: 409,
          code: 'MEMBER_ALREADY_EXISTS',
          message: 'Recipient is already an active member',
        }),
      )

    renderWithQuery(<TeamPage />)
    const emailInput = await screen.findByLabelText('Member email')
    const submitButton = screen.getByRole('button', { name: 'Create invitation' })

    await user.type(emailInput, 'first@oxii.local')
    await user.click(submitButton)
    expect(await screen.findByText(DEV_TOKEN)).toBeTruthy()
    expect((emailInput as HTMLInputElement).value).toBe('')

    await user.type(emailInput, 'second@oxii.local')
    await user.click(submitButton)
    expect(await screen.findByText(DEV_TOKEN_2)).toBeTruthy()
    expect(screen.getByText(DEV_TOKEN)).toBeTruthy()

    await user.type(emailInput, 'staff@oxii.local')
    await user.click(submitButton)
    expect(await screen.findByText(/already belongs to an active member/i)).toBeTruthy()
    expect(screen.getByText(DEV_TOKEN)).toBeTruthy()
    expect(screen.getByText(DEV_TOKEN_2)).toBeTruthy()

    await user.click(screen.getByRole('button', { name: 'Dismiss token for first@oxii.local' }))
    expect(screen.queryByText(DEV_TOKEN)).toBeNull()
    expect(screen.getByText(DEV_TOKEN_2)).toBeTruthy()
  })

  it('switches to invitations tab and revokes pending invitation via AlertDialog', async () => {
    const user = userEvent.setup()
    vi.mocked(inviteTeamMember).mockResolvedValueOnce({
      status: 'invited',
      invitation: { ...PENDING_INVITATION, email: 'pending@oxii.local' },
      event_type: 'team.invited.v1',
      invite_token: DEV_TOKEN,
    })
    vi.mocked(revokeTeamInvitation).mockResolvedValueOnce({
      status: 'revoked',
      invitation: { ...PENDING_INVITATION, status: 'revoked', version: 2 },
      event_type: 'team.invitation_revoked.v1',
    })

    renderWithQuery(<TeamPage />)
    await user.type(await screen.findByLabelText('Member email'), 'pending@oxii.local')
    await user.click(screen.getByRole('button', { name: 'Create invitation' }))
    expect(await screen.findByText(DEV_TOKEN)).toBeTruthy()

    await user.click(await screen.findByRole('tab', { name: 'Invitations' }))

    const panel = await screen.findByRole('tabpanel')
    const table = within(panel).getByRole('table')
    expect(await within(table).findByText('pending@oxii.local')).toBeTruthy()
    expect(within(table).getByText('Pending')).toBeTruthy()
    expect(screen.queryByText('Tertunda')).toBeNull()

    await user.click(within(table).getByRole('button', { name: 'Revoke' }))
    const dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Revoke invitation' }))

    await waitFor(() => {
      expect(revokeTeamInvitation).toHaveBeenCalledWith(
        INVITATION_ID,
        { expected_version: 1 },
        expect.stringMatching(UUID_REGEX),
      )
    })
    await waitFor(() => {
      expect(screen.queryByText(DEV_TOKEN)).toBeNull()
    })
  })

  it('enables permission override toggle for owner and disables for admin', async () => {
    const user = userEvent.setup()
    vi.mocked(updateTeamPermission).mockResolvedValueOnce(PERMISSIONS_DATA)

    const { unmount } = renderWithQuery(<TeamPage />)
    await user.click(await screen.findByRole('tab', { name: 'Role permissions' }))
    const ownerSwitch = await screen.findByRole('switch', {
      name: 'Manage invitations for Manager',
    })
    expect(ownerSwitch).toHaveProperty('disabled', false)

    await user.click(ownerSwitch)
    await waitFor(() => {
      expect(updateTeamPermission).toHaveBeenCalledWith(
        { role: 'manager', permission: 'team:invite', granted: true },
        expect.stringMatching(UUID_REGEX),
      )
    })
    unmount()

    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('admin', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    renderWithQuery(<TeamPage />)
    await user.click(await screen.findByRole('tab', { name: 'Role permissions' }))
    const adminSwitch = await screen.findByRole('switch', {
      name: 'Manage invitations for Manager',
    })
    expect(adminSwitch).toHaveProperty('disabled', true)
    expect(
      screen.getByText(/Only workspace owners can modify role permission overrides/i),
    ).toBeTruthy()
  })

  it('loads team activity tab and shows plain-English summaries', async () => {
    const user = userEvent.setup()
    renderWithQuery(<TeamPage />)

    await user.click(await screen.findByRole('tab', { name: 'Activity' }))
    expect(await screen.findByText('Invitation created')).toBeTruthy()
    expect(screen.getByText('Invited pending@oxii.local as Staff.')).toBeTruthy()
  })
})

describe('MemberRemovePage', () => {
  it('avoids fetching members and shows permission alert for unauthorized roles', async () => {
    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('staff', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    renderWithQuery(<MemberRemovePage />)

    expect(await screen.findByText('Permission required')).toBeTruthy()
    expect(listTeamMembers).not.toHaveBeenCalled()
  })

  it('preselects member with active jobs and requires reassignment before enabling confirm', async () => {
    const user = userEvent.setup()
    vi.mocked(removeTeamMember).mockResolvedValueOnce({
      member_id: STAFF_MEMBER_ID,
      user_id: STAFF_USER_ID,
      status: 'revoked',
      reassigned_jobs_count: 2,
      revoked_sessions_count: 1,
      version: 4,
      event_type: 'team.member_removed.v1',
    })

    renderWithQuery(<MemberRemovePage initialMemberId={STAFF_MEMBER_ID} />)

    expect(await screen.findByText(/Active jobs reassignment required/i)).toBeTruthy()
    const removeButton = screen.getByRole('button', { name: 'Remove member' })
    expect(removeButton).toHaveProperty('disabled', true)

    await user.click(screen.getByLabelText('Reassign active jobs to'))
    const listbox = await screen.findByRole('listbox')
    expect(within(listbox).queryByText(/staff@oxii\.local/)).toBeNull()
    await user.click(within(listbox).getByText(/manager@oxii\.local/))

    expect(removeButton).toHaveProperty('disabled', false)
    await user.type(screen.getByLabelText('Removal reason (optional)'), 'Team rotation')
    await user.click(removeButton)

    const dialog = await screen.findByRole('alertdialog')
    expect(within(dialog).getByText(/2 active jobs will be reassigned immediately/i)).toBeTruthy()
    await user.click(within(dialog).getByRole('button', { name: 'Confirm removal' }))

    await waitFor(() => {
      expect(removeTeamMember).toHaveBeenCalledWith(
        STAFF_MEMBER_ID,
        {
          expected_version: 3,
          reassign_to_user_id: MANAGER_USER_ID,
          reason: 'Team rotation',
        },
        expect.stringMatching(UUID_REGEX),
      )
    })
    expect(await screen.findByText('Member removed')).toBeTruthy()
    expect(screen.getByText(/Reassigned jobs: 2, revoked sessions: 1/)).toBeTruthy()
  })

  it('removes member with zero active jobs without reassignment target', async () => {
    const user = userEvent.setup()
    vi.mocked(removeTeamMember).mockResolvedValueOnce({
      member_id: MANAGER_MEMBER_ID,
      user_id: MANAGER_USER_ID,
      status: 'revoked',
      reassigned_jobs_count: 0,
      revoked_sessions_count: 1,
      version: 4,
      event_type: 'team.member_removed.v1',
    })

    renderWithQuery(<MemberRemovePage initialMemberId={MANAGER_MEMBER_ID} />)

    const removeButton = await screen.findByRole('button', { name: 'Remove member' })
    expect(removeButton).toHaveProperty('disabled', false)

    await user.click(removeButton)
    const dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Confirm removal' }))

    await waitFor(() => {
      expect(removeTeamMember).toHaveBeenCalledWith(
        MANAGER_MEMBER_ID,
        {
          expected_version: 3,
          reassign_to_user_id: null,
          reason: null,
        },
        expect.stringMatching(UUID_REGEX),
      )
    })
    expect(await screen.findByText('Member removed')).toBeTruthy()
  })

  it('blocks sole owner proactively and handles co-owner 409 conflicts', async () => {
    const user = userEvent.setup()
    const { unmount } = renderWithQuery(<MemberRemovePage initialMemberId={OWNER_MEMBER_ID} />)

    const alert = await screen.findByRole('alert')
    expect(within(alert).getByText(/Sole owner cannot be removed/i)).toBeTruthy()
    expect(
      within(alert).getByRole('link', { name: /Transfer ownership in workspace settings/i }),
    ).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Remove member' })).toHaveProperty('disabled', true)
    unmount()

    const coOwnerMembers = [
      ...MEMBERS,
      {
        member_id: 'c2d3e4f5-a6b7-4c8d-9e0f-1a2b3c4d5e6f',
        user_id: 'd3e4f5a6-b7c8-4d9e-0f1a-2b3c4d5e6f7a',
        email: 'coowner@oxii.local',
        role: 'owner',
        status: 'active',
        effective_permissions: [...TEAM_ALL_PERMISSIONS],
        active_jobs_count: 0,
        created_at: '2026-12-05T08:00:00Z',
      },
    ]
    vi.mocked(listTeamMembers).mockResolvedValueOnce({
      items: coOwnerMembers,
      total: coOwnerMembers.length,
      limit: 100,
      offset: 0,
    })
    vi.mocked(removeTeamMember).mockRejectedValueOnce(
      new BffError({
        status: 409,
        code: 'ACCOUNT_OWNERSHIP_CONFLICT',
        message: 'Cannot remove the sole active workspace owner',
      }),
    )

    renderWithQuery(<MemberRemovePage initialMemberId={OWNER_MEMBER_ID} />)

    await user.click(await screen.findByRole('button', { name: 'Remove member' }))
    let dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Confirm removal' }))
    expect(await screen.findByText(/sole active workspace owner cannot be removed/i)).toBeTruthy()

    vi.mocked(removeTeamMember).mockRejectedValueOnce(
      new BffError({
        status: 409,
        code: 'ACTIVE_WORK_UNASSIGNED',
        message: 'Reassign active jobs before removing this member',
      }),
    )

    await user.click(screen.getByRole('button', { name: 'Remove member' }))
    dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Confirm removal' }))
    expect(await screen.findByText(/still holds active jobs/i)).toBeTruthy()
  })

  it('clears previous success alert when switching to another member', async () => {
    const user = userEvent.setup()
    vi.mocked(removeTeamMember).mockResolvedValueOnce({
      member_id: MANAGER_MEMBER_ID,
      user_id: MANAGER_USER_ID,
      status: 'revoked',
      reassigned_jobs_count: 0,
      revoked_sessions_count: 1,
      version: 4,
      event_type: 'team.member_removed.v1',
    })

    renderWithQuery(<MemberRemovePage initialMemberId={MANAGER_MEMBER_ID} />)

    await user.click(await screen.findByRole('button', { name: 'Remove member' }))
    const dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Confirm removal' }))
    expect(await screen.findByText('Member removed')).toBeTruthy()

    await user.click(screen.getByRole('button', { name: /owner@oxii\.local/ }))
    expect(screen.queryByText('Member removed')).toBeNull()
  })

  it('blocks admin callers from removing admin targets in MemberRemovePage', async () => {
    const adminMemberId = 'a0b1c2d3-e4f5-4a6b-8c7d-9e0f1a2b3c4d'
    vi.mocked(listTeamMembers).mockResolvedValueOnce({
      items: [
        ...MEMBERS,
        {
          member_id: adminMemberId,
          user_id: 'b1c2d3e4-f5a6-4b7c-9d8e-0f1a2b3c4d5e',
          email: 'admin@oxii.local',
          role: 'admin',
          status: 'active',
          effective_permissions: ['team:use', 'team:invite', 'workspace:use'],
          active_jobs_count: 0,
          created_at: '2026-12-04T08:00:00Z',
        },
      ],
      total: 4,
      limit: 100,
      offset: 0,
    })
    workspaceHookMock.mockReturnValue({
      data: makeWorkspace('admin', 3),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })

    renderWithQuery(<MemberRemovePage initialMemberId={adminMemberId} />)
    expect(await screen.findByText('Owner permission required')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Remove member' })).toHaveProperty('disabled', true)
  })
})

describe('InvitationRespondPage', () => {
  it('reads and strips hash token, accepts, and declines with UUID Idempotency-Key', async () => {
    const user = userEvent.setup()
    window.history.replaceState(null, '', `/team/invitations#token=${DEV_TOKEN}`)
    vi.mocked(acceptTeamInvitation).mockResolvedValueOnce({
      status: 'accepted',
      invitation: { ...PENDING_INVITATION, status: 'accepted', version: 2 },
      membership_id: MANAGER_MEMBER_ID,
      event_type: 'team.invitation_accepted.v1',
    })
    vi.mocked(rejectTeamInvitation).mockResolvedValueOnce({
      status: 'rejected',
      invitation: { ...PENDING_INVITATION, status: 'rejected', version: 2 },
      event_type: 'team.invitation_rejected.v1',
    })

    renderWithQuery(<InvitationRespondPage />)

    await waitFor(() => {
      expect(window.location.hash).toBe('')
    })
    const input = screen.getByLabelText('One-time token') as HTMLInputElement
    expect(input.value).toBe(DEV_TOKEN)

    await user.click(screen.getByRole('button', { name: 'Accept invitation' }))
    await waitFor(() => {
      expect(acceptTeamInvitation).toHaveBeenCalledWith(
        { token: DEV_TOKEN },
        expect.stringMatching(UUID_REGEX),
      )
    })
    expect(await screen.findByText('Invitation accepted')).toBeTruthy()

    await user.type(input, DEV_TOKEN)
    await user.click(screen.getByRole('button', { name: 'Decline invitation' }))
    await waitFor(() => {
      expect(rejectTeamInvitation).toHaveBeenCalledWith(
        { token: DEV_TOKEN },
        expect.stringMatching(UUID_REGEX),
      )
    })
    expect(await screen.findByText('Invitation declined')).toBeTruthy()
  })

  it('shows explicit error alert when permissions query fails in TeamPage', async () => {
    vi.mocked(getTeamPermissions).mockRejectedValueOnce(new Error('Permissions unavailable'))
    renderWithQuery(<TeamPage />)
    expect(await screen.findByText('Unable to load permissions')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy()
  })
})
