import { describe, expect, it, vi } from 'vitest'

import type { WorkspaceDetail } from '@/features/workspace/schemas/workspace.schema'
import { canAccessWorkspaceLibrary } from './workspace-access'

const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'

function makeWorkspace(overrides: Partial<WorkspaceDetail> = {}): WorkspaceDetail {
  return {
    id: TENANT_ID,
    tenant_id: TENANT_ID,
    name: 'Toko Sumber Rejeki',
    slug: 'toko-sumber-rejeki',
    workspace_slug: 'toko-sumber-rejeki',
    status: 'active',
    version: 2,
    membership_role: 'owner',
    membership_status: 'active',
    currency: 'IDR',
    timezone: 'Asia/Jakarta',
    business_hours: {},
    branches: [],
    ...overrides,
  }
}

describe('canAccessWorkspaceLibrary', () => {
  it('requires a canonical USER in a deployed build', () => {
    vi.stubEnv('NODE_ENV', 'production')
    try {
      expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: 'USER' }))).toBe(true)
      for (const role of ['owner', 'editor', 'user', 'ADMIN']) {
        expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: role }))).toBe(false)
      }
    } finally {
      vi.unstubAllEnvs()
    }
  })

  it('admits the canonical verified USER role and its lowercase record', () => {
    expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: 'USER' }))).toBe(true)
    expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: 'user' }))).toBe(true)
  })

  it('preserves the legacy owner and editor roles', () => {
    expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: 'owner' }))).toBe(true)
    expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: 'editor' }))).toBe(true)
  })

  it('never admits ADMIN or unrelated roles', () => {
    for (const role of ['ADMIN', 'admin', 'manager', 'viewer', '']) {
      expect(canAccessWorkspaceLibrary(makeWorkspace({ membership_role: role }))).toBe(false)
    }
  })

  it('requires an active membership', () => {
    for (const status of ['invited', 'suspended', 'left']) {
      expect(
        canAccessWorkspaceLibrary(
          makeWorkspace({ membership_role: 'USER', membership_status: status }),
        ),
      ).toBe(false)
    }
  })

  it('denies access while the workspace is unknown', () => {
    expect(canAccessWorkspaceLibrary(undefined)).toBe(false)
  })
})
