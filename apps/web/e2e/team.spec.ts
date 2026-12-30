import { readFileSync } from 'node:fs'
import { expect, test, type Page, type Route } from '@playwright/test'

const credentials = Object.fromEntries(
  readFileSync('/workspace/.oxii-demo-credentials', 'utf8')
    .trim()
    .split('\n')
    .map((line) => {
      const separator = line.indexOf('=')
      return [line.slice(0, separator), line.slice(separator + 1)]
    }),
)

function credential(name: string): string {
  const value = credentials[name]
  if (!value) throw new Error(`Missing demo credential: ${name}`)
  return value
}

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/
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
const DEV_TOKEN = 'e2e-one-time-invite-token-abcdef123456'
const DEV_TOKEN_2 = 'e2e-one-time-invite-token-second654321'

const WORKSPACE = {
  id: TENANT_ID,
  tenant_id: TENANT_ID,
  name: 'Toko Utama',
  slug: 'toko-utama',
  workspace_slug: 'toko-utama',
  status: 'active',
  version: 2,
  membership_role: 'owner',
  membership_status: 'active',
  currency: 'IDR',
  timezone: 'Asia/Jakarta',
  business_hours: {},
  branches: [],
}

const MEMBERS = [
  {
    member_id: OWNER_MEMBER_ID,
    user_id: OWNER_USER_ID,
    email: 'owner@toko.id',
    role: 'owner',
    status: 'active',
    effective_permissions: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:manage_permissions',
      'team:view_activity',
    ],
    active_jobs_count: 0,
    created_at: '2026-12-01T08:00:00Z',
  },
  {
    member_id: STAFF_MEMBER_ID,
    user_id: STAFF_USER_ID,
    email: 'staff@toko.id',
    role: 'staff',
    status: 'active',
    effective_permissions: ['workspace:use', 'jobs:read', 'jobs:write'],
    active_jobs_count: 3,
    created_at: '2026-12-02T08:00:00Z',
  },
  {
    member_id: MANAGER_MEMBER_ID,
    user_id: MANAGER_USER_ID,
    email: 'manager@toko.id',
    role: 'manager',
    status: 'active',
    effective_permissions: ['workspace:use', 'jobs:read', 'jobs:write', 'team:view_activity'],
    active_jobs_count: 0,
    created_at: '2026-12-03T08:00:00Z',
  },
]

const PERMISSIONS = {
  defaults: {
    owner: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:manage_permissions',
      'team:view_activity',
    ],
    admin: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:view_activity',
    ],
    manager: ['workspace:use', 'jobs:read', 'jobs:write', 'team:view_activity'],
    staff: ['workspace:use', 'jobs:read', 'jobs:write'],
    approver: ['workspace:use', 'jobs:read'],
    viewer: ['workspace:use', 'jobs:read'],
  },
  overrides: [],
  effective: {
    owner: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:manage_permissions',
      'team:view_activity',
    ],
    admin: [
      'team:use',
      'team:invite',
      'team:manage_members',
      'team:manage_roles',
      'team:view_activity',
    ],
    manager: ['workspace:use', 'jobs:read', 'jobs:write', 'team:view_activity'],
    staff: ['workspace:use', 'jobs:read', 'jobs:write'],
    approver: ['workspace:use', 'jobs:read'],
    viewer: ['workspace:use', 'jobs:read'],
  },
}

type Captured = {
  path: string
  method: string
  idempotencyKey: string | null
  body: string
}

async function signIn(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
}

function capture(route: Route): Captured {
  const request = route.request()
  return {
    path: new URL(request.url()).pathname,
    method: request.method(),
    idempotencyKey: request.headers()['idempotency-key'] ?? null,
    body: request.postData() ?? '',
  }
}

async function fulfill(route: Route, status: number, payload: unknown): Promise<void> {
  await route.fulfill({
    status,
    contentType: 'application/json',
    body: JSON.stringify(payload),
  })
}

test('E2E-TEM-001 manages invites with persistent token tray, navbar, revocation, and accept flow', async ({
  page,
}) => {
  await signIn(page)

  let invitations: Array<Record<string, unknown>> = []
  const inviteCalls: Captured[] = []
  const revokeCalls: Captured[] = []

  await page.route('**/bff/workspaces/current', async (route) => {
    await fulfill(route, 200, { data: WORKSPACE, request_id: 'stub-ws' })
  })

  await page.route('**/bff/team/**', async (route) => {
    const call = capture(route)

    if (call.path === '/bff/team/members' && call.method === 'GET') {
      await fulfill(route, 200, {
        data: { items: MEMBERS, total: MEMBERS.length, limit: 50, offset: 0 },
        request_id: 'stub-members',
      })
      return
    }

    if (call.path === '/bff/team/invitations' && call.method === 'GET') {
      await fulfill(route, 200, {
        data: { items: invitations, total: invitations.length, limit: 50, offset: 0 },
        request_id: 'stub-invitations',
      })
      return
    }

    if (call.path === '/bff/team/permissions' && call.method === 'GET') {
      await fulfill(route, 200, { data: PERMISSIONS, request_id: 'stub-perms' })
      return
    }

    if (call.path === '/bff/team/activity' && call.method === 'GET') {
      await fulfill(route, 200, {
        data: {
          items: [
            {
              id: ACTIVITY_ID,
              action: 'team.invited.v1',
              resource_type: 'team_invitation',
              resource_id: INVITATION_ID,
              actor_user_id: OWNER_USER_ID,
              details: { email: 'new@toko.id', role: 'staff' },
              created_at: '2026-12-30T08:00:00Z',
            },
          ],
          total: 1,
          limit: 50,
          offset: 0,
        },
        request_id: 'stub-activity',
      })
      return
    }

    if (call.path === '/bff/team/requests' && call.method === 'POST') {
      inviteCalls.push(call)
      const body = JSON.parse(call.body || '{}') as { email?: string; role?: string }
      if (body.email === 'staff@toko.id') {
        await fulfill(route, 409, {
          error: {
            code: 'MEMBER_ALREADY_EXISTS',
            message: 'Recipient is already an active member',
          },
          request_id: 'stub-dup',
        })
        return
      }
      const isSecond = body.email === 'second@toko.id'
      const created = {
        id: isSecond ? INVITATION_ID_2 : INVITATION_ID,
        tenant_id: TENANT_ID,
        email: body.email ?? 'new@toko.id',
        role: body.role ?? 'staff',
        permissions: [],
        status: 'pending',
        version: 1,
        invited_by_user_id: OWNER_USER_ID,
        expires_at: '2027-01-02T08:00:00Z',
        accepted_at: null,
        revoked_at: null,
        created_at: '2026-12-30T08:00:00Z',
      }
      invitations = [created, ...invitations]
      await fulfill(route, 201, {
        data: {
          status: 'invited',
          invitation: created,
          event_type: 'team.invited.v1',
          invite_token: isSecond ? DEV_TOKEN_2 : DEV_TOKEN,
        },
        request_id: 'stub-invited',
      })
      return
    }

    if (call.path === `/bff/team/invitations/${INVITATION_ID}/revoke` && call.method === 'POST') {
      revokeCalls.push(call)
      invitations = invitations.map((item) =>
        item.id === INVITATION_ID ? { ...item, status: 'revoked', version: 2 } : item,
      )
      await fulfill(route, 200, {
        data: {
          status: 'revoked',
          invitation: invitations.find((item) => item.id === INVITATION_ID),
          event_type: 'team.invitation_revoked.v1',
        },
        request_id: 'stub-revoked',
      })
      return
    }

    if (call.path === '/bff/team/invitations/accept' && call.method === 'POST') {
      inviteCalls.push(call)
      await fulfill(route, 200, {
        data: {
          status: 'accepted',
          invitation: { ...invitations[0], status: 'accepted', version: 2 },
          membership_id: MANAGER_MEMBER_ID,
          event_type: 'team.invitation_accepted.v1',
        },
        request_id: 'stub-accepted',
      })
      return
    }

    await route.continue()
  })

  await page.goto('/team')
  await expect(page).toHaveURL(/\/team$/)
  await expect(
    page
      .getByRole('navigation', { name: 'Primary navigation' })
      .getByRole('link', { name: 'Team' }),
  ).toHaveAttribute('aria-current', 'page')
  await expect(page.getByRole('heading', { name: 'Team & Permissions' })).toBeVisible()
  await expect(page.getByRole('table').getByText('staff@toko.id')).toBeVisible()

  await page.getByLabel('Member email').fill('staff@toko.id')
  await page.getByRole('button', { name: 'Create invitation' }).click()
  await expect.poll(() => inviteCalls.length).toBe(1)
  expect(inviteCalls[0]?.idempotencyKey).toMatch(UUID_V4)
  await expect(page.locator('[data-slot="alert"]')).toContainText(/active member/i)

  await page.getByLabel('Member email').fill('new@toko.id')
  await page.getByRole('button', { name: 'Create invitation' }).click()
  await expect.poll(() => inviteCalls.length).toBe(2)
  await expect(page.getByText(DEV_TOKEN)).toBeVisible()

  await page.getByLabel('Member email').fill('second@toko.id')
  await page.getByRole('button', { name: 'Create invitation' }).click()
  await expect.poll(() => inviteCalls.length).toBe(3)
  await expect(page.getByText(DEV_TOKEN)).toBeVisible()
  await expect(page.getByText(DEV_TOKEN_2)).toBeVisible()

  await page.getByRole('tab', { name: 'Invitations' }).click()
  const invitationsTable = page.getByRole('tabpanel').getByRole('table')
  await expect(invitationsTable.getByText('new@toko.id', { exact: true })).toBeVisible()
  await expect(invitationsTable.getByText('Pending').first()).toBeVisible()
  await expect(page.getByText('Tertunda')).toHaveCount(0)

  const newRow = invitationsTable.locator('tr', { hasText: 'new@toko.id' })
  await newRow.getByRole('button', { name: 'Revoke' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Revoke invitation' }).click()
  await expect.poll(() => revokeCalls.length).toBe(1)
  expect(revokeCalls[0]?.idempotencyKey).toMatch(UUID_V4)
  await expect(newRow.getByText('Revoked')).toBeVisible()

  await page.getByRole('tab', { name: 'Role permissions' }).click()
  await expect(page.getByText('Manage invitations')).toBeVisible()

  await page.getByRole('tab', { name: 'Activity' }).click()
  await expect(page.getByText('Invited new@toko.id as Staff.')).toBeVisible()

  await page.goto(`/team/invitations#token=${DEV_TOKEN}`)
  await expect(page.getByRole('heading', { name: 'Respond to team invitation' })).toBeVisible()
  await expect.poll(() => new URL(page.url()).hash).toBe('')
  await page.getByRole('button', { name: 'Accept invitation' }).click()
  await expect.poll(() => inviteCalls.length).toBe(4)
  expect(inviteCalls[3]?.path).toBe('/bff/team/invitations/accept')
  await expect(page.locator('[data-slot="alert"]')).toContainText(/Invitation accepted/i)
})

test('E2E-TEM-002 removes member with active job reassignment and locks sole owner', async ({
  page,
}) => {
  await signIn(page)

  let members = [...MEMBERS]
  let workspaceVersion = WORKSPACE.version
  const removeCalls: Captured[] = []

  await page.route('**/bff/workspaces/current', async (route) => {
    await fulfill(route, 200, {
      data: { ...WORKSPACE, version: workspaceVersion },
      request_id: 'stub-ws',
    })
  })

  await page.route('**/bff/team/permissions', async (route) => {
    await fulfill(route, 200, { data: PERMISSIONS, request_id: 'stub-perms' })
  })

  await page.route('**/bff/team/members**', async (route) => {
    const call = capture(route)

    if (call.path === '/bff/team/members' && call.method === 'GET') {
      await fulfill(route, 200, {
        data: { items: members, total: members.length, limit: 100, offset: 0 },
        request_id: 'stub-members',
      })
      return
    }

    if (call.path === `/bff/team/members/${STAFF_MEMBER_ID}/remove` && call.method === 'POST') {
      removeCalls.push(call)
      workspaceVersion += 1
      members = members.map((member) =>
        member.member_id === STAFF_MEMBER_ID ? { ...member, status: 'revoked' } : member,
      )
      await fulfill(route, 200, {
        data: {
          member_id: STAFF_MEMBER_ID,
          user_id: STAFF_USER_ID,
          status: 'revoked',
          reassigned_jobs_count: 3,
          revoked_sessions_count: 2,
          version: workspaceVersion,
          event_type: 'team.member_removed.v1',
        },
        request_id: 'stub-removed',
      })
      return
    }

    await route.continue()
  })

  await page.goto('/team/members/remove')
  await expect(page.getByRole('heading', { name: 'Remove member' })).toBeVisible()

  await page.getByRole('button', { name: /staff@toko\.id/ }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(
    /Active jobs reassignment required/i,
  )
  const submitButton = page.getByRole('button', { name: 'Remove member' })
  await expect(submitButton).toBeDisabled()

  await page.getByLabel('Reassign active jobs to').click()
  await page.getByRole('option', { name: /manager@toko\.id/ }).click()
  await page.getByLabel('Removal reason (optional)').fill('Role transition')
  await expect(submitButton).toBeEnabled()

  await submitButton.click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Confirm removal' }).click()

  await expect.poll(() => removeCalls.length).toBe(1)
  expect(removeCalls[0]?.idempotencyKey).toMatch(UUID_V4)
  const firstPayload = JSON.parse(removeCalls[0]?.body || '{}') as {
    expected_version?: number
    reassign_to_user_id?: string | null
    reason?: string | null
  }
  expect(firstPayload.reassign_to_user_id).toBe(MANAGER_USER_ID)
  expect(firstPayload.reason).toBe('Role transition')
  await expect(page.locator('[data-slot="alert"]')).toContainText(/Reassigned jobs: 3/)

  await page.getByRole('button', { name: /owner@toko\.id/ }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/Sole owner cannot be removed/i)
  await expect(submitButton).toBeDisabled()
})
