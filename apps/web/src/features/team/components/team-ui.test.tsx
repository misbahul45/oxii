import '@testing-library/jest-dom/vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))
vi.mock('next/headers', () => ({
  cookies: vi.fn().mockResolvedValue({ get: () => undefined, set: vi.fn() }),
}))
vi.mock('next/navigation', () => ({
  usePathname: () => '/team',
}))
vi.mock('next-themes', () => ({
  useTheme: () => ({ theme: 'light', setTheme: vi.fn() }),
}))
vi.mock('@/features/auth/api/auth.api', () => ({
  fetchSessionUser: vi.fn().mockResolvedValue({ email: 'owner@toko.id' }),
}))
vi.mock('@/features/auth/hooks/use-auth', () => ({
  useLogout: () => ({ mutate: vi.fn(), isPending: false }),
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

import { POST as acceptRoute } from '@/app/bff/team/invitations/accept/route'
import { PATCH as permissionsPatchRoute } from '@/app/bff/team/permissions/route'
import { POST as requestsPostRoute } from '@/app/bff/team/requests/route'
import {
  getTeamPermissions,
  listTeamActivity,
  listTeamInvitations,
  listTeamMembers,
} from '../api/team.api'
import { InvitationRespondPage } from './invitation-respond-page'
import { MemberRemovePage } from './member-remove-page'
import { TeamNav } from './team-nav'
import { TeamPage } from './team-page'

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

describe('Retired Team Governance UI', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    cleanup()
    window.history.replaceState(null, '', '/')
  })

  it('renders retired single-business notice and Bahasa Indonesia audit archive without raw UUID or enum leaks', async () => {
    vi.mocked(listTeamActivity).mockResolvedValue({
      items: [
        {
          id: '9c0d1e2f-3a4b-4c5d-ae6f-7a8b9c0d1e2f',
          action: 'team.invited.v1',
          resource_type: 'team_invitation',
          resource_id: '8b9c0d1e-2f3a-4b4c-9d5e-6f7a8b9c0d1e',
          actor_user_id: null,
          details: { email: 'staff@toko.id', role: 'staff' },
          created_at: '2026-12-20T08:00:00Z',
        },
        {
          id: '1c0d1e2f-3a4b-4c5d-ae6f-7a8b9c0d1e2a',
          action: 'team.role_updated.v1',
          resource_type: 'workspace_membership',
          resource_id: '7b9c0d1e-2f3a-4b4c-9d5e-6f7a8b9c0d1f',
          actor_user_id: null,
          details: { previous_role: 'staff', role: 'manager' },
          created_at: '2026-12-21T08:00:00Z',
        },
      ],
      total: 2,
      limit: 50,
      offset: 0,
    })

    const { container } = renderWithQuery(<TeamPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Tim & Kolaborasi' })).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { level: 2, name: 'Kebijakan bisnis tunggal' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { level: 2, name: /riwayat aktivitas tim/i }),
    ).toBeInTheDocument()
    expect(screen.getByText('Diarsipkan')).toHaveAttribute('role', 'status')
    expect(await screen.findByText('Undangan dikirim')).toBeInTheDocument()
    expect(screen.getByText('Mengundang staff@toko.id sebagai Staf.')).toBeInTheDocument()
    expect(screen.getByText('Peran anggota diperbarui')).toBeInTheDocument()
    expect(screen.getByText('Peran diubah dari Staf menjadi Manajer.')).toBeInTheDocument()
    expect(screen.getByTestId('team-audit-range')).toHaveTextContent(
      'Menampilkan 1–2 dari 2 catatan audit',
    )
    expect(container.querySelectorAll('time[datetime]').length).toBe(2)
    expect(screen.getAllByRole('link', { name: /buka bisnis saya/i })).toHaveLength(1)

    const text = container.textContent ?? ''
    expect(text).not.toContain('team_invitation')
    expect(text).not.toContain('workspace_membership')
    expect(text).not.toContain('8b9c0d1e-2f3a-4b4c-9d5e-6f7a8b9c0d1e')
    expect(text).not.toContain('team.invited.v1')
    expect(text).not.toContain('team.role_updated.v1')

    expect(getTeamPermissions).not.toHaveBeenCalled()
    expect(listTeamMembers).not.toHaveBeenCalled()
    expect(listTeamInvitations).not.toHaveBeenCalled()
  })

  it('paginates audit archive when total exceeds page size', async () => {
    const user = userEvent.setup()
    vi.mocked(listTeamActivity)
      .mockResolvedValueOnce({
        items: Array.from({ length: 50 }, (_, index) => ({
          id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}`,
          action: 'team.invited.v1',
          resource_type: 'team_invitation',
          resource_id: null,
          actor_user_id: null,
          details: { role: 'staff' },
          created_at: '2026-12-20T08:00:00Z',
        })),
        total: 119,
        limit: 50,
        offset: 0,
      })
      .mockResolvedValueOnce({
        items: Array.from({ length: 50 }, (_, index) => ({
          id: `10000000-0000-4000-8000-${String(index).padStart(12, '0')}`,
          action: 'team.role_updated.v1',
          resource_type: 'workspace_membership',
          resource_id: null,
          actor_user_id: null,
          details: { previous_role: 'staff', role: 'manager' },
          created_at: '2026-12-19T08:00:00Z',
        })),
        total: 119,
        limit: 50,
        offset: 50,
      })

    renderWithQuery(<TeamPage />)

    expect(await screen.findByTestId('team-audit-range')).toHaveTextContent(
      'Menampilkan 1–50 dari 119 catatan audit',
    )
    expect(screen.getByText('Halaman 1 dari 3')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Berikutnya' }))
    expect(await screen.findByTestId('team-audit-range')).toHaveTextContent(
      'Menampilkan 51–100 dari 119 catatan audit',
    )
    expect(listTeamActivity).toHaveBeenLastCalledWith({ limit: 50, offset: 50 })
  })

  it('renders error alert with retry button when audit activity fetch fails', async () => {
    const user = userEvent.setup()
    vi.mocked(listTeamActivity)
      .mockRejectedValueOnce(new Error('Internal error detail'))
      .mockResolvedValueOnce({ items: [], total: 0, limit: 50, offset: 0 })

    renderWithQuery(<TeamPage />)

    expect(await screen.findByText('Gagal memuat riwayat audit')).toBeInTheDocument()
    expect(
      screen.getByText('Riwayat aktivitas tim tidak dapat dimuat saat ini.'),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(
      await screen.findByText('Belum ada riwayat aktivitas tim yang tersimpan untuk bisnis ini.'),
    ).toBeInTheDocument()
  })

  it('scrubs legacy token hash and renders accessible h1 headings on retired subpages', () => {
    window.history.replaceState(null, '', '/team/invitations#token=legacy-secret-token')
    renderWithQuery(
      <>
        <InvitationRespondPage />
        <MemberRemovePage />
      </>,
    )

    expect(window.location.hash).toBe('')
    expect(
      screen.getByRole('heading', { level: 1, name: 'Undangan tim sudah ditutup' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { level: 1, name: 'Penghapusan anggota sudah ditutup' }),
    ).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: 'Buka Bisnis Saya' })).toHaveLength(2)
    expect(screen.getAllByRole('link', { name: /lihat arsip audit tim/i })).toHaveLength(2)
  })

  it('renders TeamNav with account email on desktop and mobile drawer theme switcher', async () => {
    const user = userEvent.setup()
    renderWithQuery(<TeamNav />)

    expect(screen.getByRole('link', { name: 'Tim (Arsip)' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(await screen.findByTestId('team-nav-email')).toHaveTextContent('owner@toko.id')
    await user.click(screen.getByRole('button', { name: 'Buka navigasi' }))
    expect(await screen.findByText('Tema')).toBeInTheDocument()
    expect(screen.getAllByText('owner@toko.id').length).toBeGreaterThanOrEqual(2)
  })

  it('rejects unauthenticated mutating BFF calls with 401 before CSRF or body checks', async () => {
    const reqs = [
      requestsPostRoute(
        new Request('http://localhost:3000/bff/team/requests', {
          method: 'POST',
          headers: { origin: 'https://evil.example', 'content-type': 'application/json' },
          body: '{invalid',
        }),
      ),
      acceptRoute(
        new Request('http://localhost:3000/bff/team/invitations/accept', {
          method: 'POST',
          headers: { origin: 'https://evil.example', 'content-type': 'application/json' },
          body: '{invalid',
        }),
      ),
      permissionsPatchRoute(
        new Request('http://localhost:3000/bff/team/permissions', {
          method: 'PATCH',
          headers: { origin: 'https://evil.example', 'content-type': 'application/json' },
          body: '{invalid',
        }),
      ),
    ]
    const responses = await Promise.all(reqs)
    for (const res of responses) {
      expect(res.status).toBe(401)
      expect(res.headers.get('cache-control') ?? '').toContain('no-store')
      expect((await res.json()).error.code).toBe('UNAUTHENTICATED')
    }
  })
})
