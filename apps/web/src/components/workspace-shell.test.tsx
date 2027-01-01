import '@testing-library/jest-dom/vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { WorkspaceDetail } from '@/features/workspace/schemas/workspace.schema'

const workspaceMock = vi.hoisted(() => ({
  current: undefined as WorkspaceDetail | undefined,
}))

vi.mock('next/navigation', () => ({
  usePathname: () => '/dashboard',
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), refresh: vi.fn() }),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: () => ({ data: workspaceMock.current }),
}))

vi.mock('@/features/auth/api/auth.api', () => ({
  fetchSessionUser: vi.fn(async () => ({
    id: '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c',
    tenant_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
    email: 'verified@oxii.local',
    role: 'USER',
  })),
}))

import { WorkspaceShell } from './workspace-shell'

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

function renderShell() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <WorkspaceShell>
        <div>content</div>
      </WorkspaceShell>
    </QueryClientProvider>,
  )
}

async function expectKnowledgeEntryPoints(visible: boolean) {
  const user = userEvent.setup()
  if (visible) {
    expect(await screen.findByRole('link', { name: 'Catat' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Pustaka' }))
    expect(await screen.findByRole('link', { name: 'Pengetahuan' })).toBeInTheDocument()
    return
  }
  expect(screen.queryByRole('link', { name: 'Catat' })).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Pustaka' }))
  expect(screen.queryByRole('link', { name: 'Pengetahuan' })).not.toBeInTheDocument()
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  workspaceMock.current = undefined
})

describe('WorkspaceShell knowledge access by membership role', () => {
  it('shows knowledge entry points for a verified USER role', async () => {
    workspaceMock.current = makeWorkspace({ membership_role: 'USER' })
    renderShell()
    await expectKnowledgeEntryPoints(true)
  })

  it('shows knowledge entry points for a lowercase user role record', async () => {
    workspaceMock.current = makeWorkspace({ membership_role: 'user' })
    renderShell()
    await expectKnowledgeEntryPoints(true)
  })

  it('keeps knowledge entry points for the legacy owner role', async () => {
    workspaceMock.current = makeWorkspace({ membership_role: 'owner' })
    renderShell()
    await expectKnowledgeEntryPoints(true)
  })

  it('keeps knowledge entry points for the legacy editor role', async () => {
    workspaceMock.current = makeWorkspace({ membership_role: 'editor' })
    renderShell()
    await expectKnowledgeEntryPoints(true)
  })

  it('never shows knowledge entry points for an ADMIN role', async () => {
    workspaceMock.current = makeWorkspace({ membership_role: 'ADMIN' })
    renderShell()
    await screen.findByText('content')
    await expectKnowledgeEntryPoints(false)
  })

  it('hides knowledge entry points when the membership is not active', async () => {
    workspaceMock.current = makeWorkspace({
      membership_role: 'USER',
      membership_status: 'invited',
    })
    renderShell()
    await screen.findByText('content')
    await expectKnowledgeEntryPoints(false)
  })

  it('hides knowledge entry points while the workspace is unknown', async () => {
    workspaceMock.current = undefined
    renderShell()
    await screen.findByText('content')
    await expectKnowledgeEntryPoints(false)
  })
})
