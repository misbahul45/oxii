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

import {
  archiveCurrentWorkspace,
  createBranch,
  createWorkspace,
  listWorkspaces,
  selectWorkspace,
  switchWorkspace,
  updateCurrentWorkspace,
} from './api/workspace.api'
import {
  workspaceBranchBodySchema,
  workspaceCreateBodySchema,
  workspaceDetailSchema,
  workspaceSelectBodySchema,
  workspaceSelectionResultSchema,
  workspaceSlugSchema,
  workspaceSwitchBodySchema,
  workspaceUpdateBodySchema,
} from './schemas/workspace.schema'

const WORKSPACE_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const BRANCH_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'

const SAMPLE_WORKSPACE = {
  id: WORKSPACE_ID,
  tenant_id: WORKSPACE_ID,
  name: 'Toko Maju',
  slug: 'toko-maju',
  workspace_slug: 'toko-maju',
  status: 'active',
  version: 1,
  membership_role: 'owner',
  membership_status: 'active',
  currency: 'IDR',
  timezone: 'Asia/Jakarta',
  business_hours: { mon: { open: '08:00', close: '17:00' } },
  branches: [{ id: BRANCH_ID, name: 'Cabang Pusat', code: 'HQ-01' }],
}

afterEach(() => {
  bffRequestMock.mockReset()
})

describe('workspace schemas', () => {
  it('normalizes valid slugs and rejects malformed slugs', () => {
    expect(workspaceSlugSchema.parse('  Toko-Maju-01  ')).toBe('toko-maju-01')
    for (const invalid of ['', 'ab', '-lead', 'trail-', 'bad_slug', 'has space', 'x'.repeat(64)]) {
      expect(workspaceSlugSchema.safeParse(invalid).success).toBe(false)
    }
  })

  it('validates select and switch request bodies strictly', () => {
    expect(
      workspaceSelectBodySchema.safeParse({ slug: 'toko-maju', expected_version: 1 }).success,
    ).toBe(true)
    expect(
      workspaceSelectBodySchema.safeParse({ slug: 'toko-maju', expected_version: 0 }).success,
    ).toBe(false)
    expect(workspaceSelectBodySchema.safeParse({ slug: 'toko-maju', token: 'leak' }).success).toBe(
      false,
    )
    expect(workspaceSwitchBodySchema.safeParse({ slug: 'toko-maju' }).success).toBe(true)
    expect(workspaceSwitchBodySchema.safeParse({}).success).toBe(true)
  })

  it('enforces IDR currency and valid IANA timezone', () => {
    expect(
      workspaceCreateBodySchema.safeParse({
        name: 'Toko Baru',
        slug: 'toko-baru',
        currency: 'IDR',
        timezone: 'Asia/Jakarta',
        business_hours: {},
      }).success,
    ).toBe(true)
    expect(
      workspaceCreateBodySchema.safeParse({
        name: 'Toko Baru',
        slug: 'toko-baru',
        currency: 'USD',
        timezone: 'Asia/Jakarta',
        business_hours: {},
      }).success,
    ).toBe(false)
    expect(
      workspaceCreateBodySchema.safeParse({
        name: 'Toko Baru',
        slug: 'toko-baru',
        currency: 'IDR',
        timezone: 'Mars/Olympus',
        business_hours: {},
      }).success,
    ).toBe(false)
    expect(
      workspaceUpdateBodySchema.safeParse({ expected_version: 1, currency: 'SGD' }).success,
    ).toBe(false)
    expect(workspaceBranchBodySchema.safeParse({ name: 'Cabang A', code: 'BR-01' }).success).toBe(
      true,
    )
  })

  it('validates workspace detail and rejects leaked backend token in selection result', () => {
    expect(workspaceDetailSchema.safeParse(SAMPLE_WORKSPACE).success).toBe(true)
    expect(
      workspaceSelectionResultSchema.safeParse({
        status: 'active',
        workspace: SAMPLE_WORKSPACE,
        event_type: 'workspace.active.v1',
      }).success,
    ).toBe(true)
    expect(
      workspaceSelectionResultSchema.safeParse({
        status: 'active',
        workspace: SAMPLE_WORKSPACE,
        event_type: 'workspace.active.v1',
        token: 'raw-jwt-must-not-leak',
      }).success,
    ).toBe(false)
  })
})

describe('workspace api client', () => {
  it('sends Idempotency-Key when selecting a workspace and returns no raw token', async () => {
    bffRequestMock.mockResolvedValue({
      status: 'active',
      workspace: SAMPLE_WORKSPACE,
      event_type: 'workspace.active.v1',
      token: 'raw-backend-jwt-secret',
    })

    const result = await selectWorkspace(
      { slug: 'toko-maju', expected_version: 1 },
      IDEMPOTENCY_KEY,
    )

    expect(bffRequestMock).toHaveBeenCalledWith(
      '/bff/workspace/requests',
      expect.objectContaining({
        method: 'POST',
        body: { slug: 'toko-maju', expected_version: 1 },
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      }),
    )
    expect(result).toEqual({
      status: 'active',
      workspace: SAMPLE_WORKSPACE,
      event_type: 'workspace.active.v1',
    })
    expect('token' in result).toBe(false)
    expect(JSON.stringify(result)).not.toContain('raw-backend-jwt-secret')
  })

  it('sends Idempotency-Key when switching workspaces and propagates 403/409 errors', async () => {
    bffRequestMock.mockResolvedValue({
      status: 'active',
      workspace: SAMPLE_WORKSPACE,
      event_type: 'workspace.switched.v1',
    })

    const switched = await switchWorkspace(
      WORKSPACE_ID,
      { slug: 'toko-maju', expected_version: 1 },
      IDEMPOTENCY_KEY,
    )
    expect(switched.event_type).toBe('workspace.switched.v1')
    expect(bffRequestMock).toHaveBeenCalledWith(
      `/bff/workspaces/${WORKSPACE_ID}/switch`,
      expect.objectContaining({
        method: 'POST',
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      }),
    )

    bffRequestMock.mockRejectedValueOnce(
      Object.assign(new Error('Workspace is unavailable'), {
        name: 'BffError',
        status: 403,
        code: 'WORKSPACE_UNAVAILABLE',
      }),
    )
    await expect(
      switchWorkspace(WORKSPACE_ID, { slug: 'revoked' }, IDEMPOTENCY_KEY),
    ).rejects.toMatchObject({ status: 403, code: 'WORKSPACE_UNAVAILABLE' })

    bffRequestMock.mockRejectedValueOnce(
      Object.assign(new Error('Version conflict'), {
        name: 'BffError',
        status: 409,
        code: 'VERSION_CONFLICT',
      }),
    )
    await expect(
      updateCurrentWorkspace({ expected_version: 1, name: 'Stale' }, IDEMPOTENCY_KEY),
    ).rejects.toMatchObject({ status: 409, code: 'VERSION_CONFLICT' })
  })

  it('forwards Idempotency-Key for create, update, branch, archive, and lists workspaces', async () => {
    bffRequestMock.mockResolvedValueOnce({
      items: [
        {
          id: WORKSPACE_ID,
          name: 'Toko Maju',
          slug: 'toko-maju',
          status: 'active',
          version: 1,
          membership_role: 'owner',
          membership_status: 'active',
        },
      ],
      total: 1,
      limit: 20,
      offset: 0,
    })
    const listed = await listWorkspaces()
    expect(listed.total).toBe(1)

    bffRequestMock.mockResolvedValueOnce(SAMPLE_WORKSPACE)
    await createWorkspace(
      {
        name: 'Toko Maju',
        slug: 'toko-maju',
        currency: 'IDR',
        timezone: 'Asia/Jakarta',
        business_hours: {},
      },
      IDEMPOTENCY_KEY,
    )
    expect(bffRequestMock).toHaveBeenLastCalledWith(
      '/bff/workspaces',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      }),
    )

    bffRequestMock.mockResolvedValueOnce({ id: BRANCH_ID, name: 'Cabang A', code: 'BR-01' })
    await createBranch({ name: 'Cabang A', code: 'BR-01' }, IDEMPOTENCY_KEY)
    expect(bffRequestMock).toHaveBeenLastCalledWith(
      '/bff/workspaces/current/branches',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      }),
    )

    bffRequestMock.mockResolvedValueOnce({
      workspace_id: WORKSPACE_ID,
      status: 'archived',
      revoked_sessions: 1,
      version: 2,
    })
    await archiveCurrentWorkspace({ expected_version: 1 }, IDEMPOTENCY_KEY)
    expect(bffRequestMock).toHaveBeenLastCalledWith(
      '/bff/workspaces/current/archive',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      }),
    )
  })
})
