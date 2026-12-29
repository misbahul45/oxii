import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const refreshMock = vi.hoisted(() => vi.fn())

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: vi.fn(), refresh: refreshMock }),
}))
vi.mock('@/features/auth/components/sign-out-button', () => ({
  SignOutButton: () => <button type="button">Sign out</button>,
}))
vi.mock('@/features/auth/account-security/api/account-security.api', () => ({
  deactivateAccount: vi.fn(),
  listSessions: vi.fn(),
  revokeSession: vi.fn(),
}))

import {
  listSessions,
  revokeSession,
} from '@/features/auth/account-security/api/account-security.api'

import { ActiveSessionsCard } from './active-sessions-card'

const EMAIL = 'demo@oxii.local'
const CURRENT_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'
const OTHER_ID = '7c9b1e04-2a5d-4f38-9e7a-1d2c3b4a5f60'

function renderCard() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <ActiveSessionsCard email={EMAIL} />
    </QueryClientProvider>,
  )
}

function sessionsPayload() {
  return {
    sessions: [
      {
        id: CURRENT_ID,
        created_at: '2026-01-02T03:04:05Z',
        expires_at: '2026-01-02T11:04:05Z',
        current: true,
      },
      {
        id: OTHER_ID,
        created_at: '2026-01-01T03:04:05Z',
        expires_at: '2026-01-01T11:04:05Z',
        current: false,
      },
    ],
  }
}

beforeEach(() => {
  refreshMock.mockReset()
  vi.mocked(listSessions).mockResolvedValue(sessionsPayload())
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ActiveSessionsCard', () => {
  it('lists the active sessions with their timestamps and marks the current one', async () => {
    renderCard()

    expect(await screen.findByText(EMAIL)).toBeTruthy()
    expect(screen.getByText('Sesi ini')).toBeTruthy()
    expect(screen.getByText('Sesi lain')).toBeTruthy()
    expect(screen.getAllByText(/dibuat \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}/i)).toHaveLength(2)
    expect(screen.getAllByText(/berakhir \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}/i)).toHaveLength(2)
    expect(screen.getByRole('list', { name: /sesi aktif/i })).toBeTruthy()
  })

  it('signs out the current session and only offers revocation for the others', async () => {
    renderCard()

    await screen.findByText('Sesi lain')
    expect(screen.getAllByRole('button', { name: /sign out/i })).toHaveLength(1)
    expect(screen.getAllByRole('button', { name: /cabut sesi/i })).toHaveLength(1)
  })

  it('asks for confirmation before revoking another session', async () => {
    const user = userEvent.setup()
    renderCard()

    await user.click(await screen.findByRole('button', { name: /cabut sesi dibuat/i }))

    expect(await screen.findByText(/cabut sesi ini\?/i)).toBeTruthy()
    expect(revokeSession).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: 'Batal' }))
    expect(revokeSession).not.toHaveBeenCalled()
  })

  it('revokes the confirmed session with an idempotency key and refreshes the list', async () => {
    const user = userEvent.setup()
    vi.mocked(revokeSession).mockResolvedValue({ session_id: OTHER_ID, revoked: true })
    renderCard()

    await user.click(await screen.findByRole('button', { name: /cabut sesi dibuat/i }))
    await user.click(screen.getByRole('button', { name: 'Cabut sesi' }))

    await waitFor(() => {
      expect(revokeSession).toHaveBeenCalledWith(OTHER_ID, expect.stringMatching(/^[0-9a-f-]{36}$/))
    })
    await waitFor(() => {
      expect(refreshMock).toHaveBeenCalled()
    })
    await waitFor(() => {
      expect(vi.mocked(listSessions).mock.calls.length).toBeGreaterThan(1)
    })
  })

  it('reports a failed revocation without refreshing the session list', async () => {
    const user = userEvent.setup()
    vi.mocked(revokeSession).mockRejectedValue(
      Object.assign(new Error('Sesi sudah tidak aktif'), {
        name: 'BffError',
        status: 409,
        code: 'SESSION_UNAVAILABLE',
      }),
    )
    renderCard()

    await user.click(await screen.findByRole('button', { name: /cabut sesi dibuat/i }))
    await user.click(screen.getByRole('button', { name: 'Cabut sesi' }))

    expect(await screen.findByText(/sesi sudah tidak aktif/i)).toBeTruthy()
    expect(refreshMock).not.toHaveBeenCalled()
  })

  it('reports an empty list instead of an empty region', async () => {
    vi.mocked(listSessions).mockResolvedValue({ sessions: [] })
    renderCard()

    expect(await screen.findByText(/tidak ada sesi aktif/i)).toBeTruthy()
  })

  it('reports a load failure', async () => {
    vi.mocked(listSessions).mockRejectedValue(new Error('Gagal memuat sesi aktif'))
    renderCard()

    expect(await screen.findByRole('alert')).toBeTruthy()
  })
})
