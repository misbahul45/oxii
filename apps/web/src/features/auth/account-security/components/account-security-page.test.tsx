import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const replaceMock = vi.hoisted(() => vi.fn())

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: replaceMock, refresh: vi.fn() }),
}))
vi.mock('@/features/auth/api/auth.api', () => ({
  fetchSessionUser: vi.fn(),
}))
vi.mock('@/features/auth/components/sign-out-button', () => ({
  SignOutButton: () => <button type="button">Sign out</button>,
}))

import { fetchSessionUser } from '@/features/auth/api/auth.api'
import {
  deactivateAccount,
  listSessions,
} from '@/features/auth/account-security/api/account-security.api'

import { AccountSecurityPage } from './account-security-page'
import { DeactivateAccountDialog } from './deactivate-account-dialog'

vi.mock('@/features/auth/account-security/api/account-security.api', () => ({
  deactivateAccount: vi.fn(),
  listSessions: vi.fn(),
  revokeSession: vi.fn(),
}))

const SESSION_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'

const EMAIL = 'demo@oxii.local'

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <AccountSecurityPage />
    </QueryClientProvider>,
  )
}

function renderDialog() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <DeactivateAccountDialog />
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  replaceMock.mockReset()
  vi.mocked(fetchSessionUser).mockResolvedValue({
    id: '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c',
    tenant_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
    email: EMAIL,
    role: 'member',
  })
  vi.mocked(listSessions).mockResolvedValue({
    sessions: [
      {
        id: SESSION_ID,
        created_at: '2026-01-02T03:04:05Z',
        expires_at: '2026-01-02T11:04:05Z',
        current: true,
      },
    ],
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('AccountSecurityPage', () => {
  it('shows the signed-in account with a sign-out action and the deactivation control', async () => {
    renderPage()

    expect(await screen.findByRole('heading', { name: /keamanan akun/i })).toBeTruthy()
    expect(await screen.findByText(EMAIL)).toBeTruthy()
    expect(screen.getByText('Sesi ini')).toBeTruthy()
    expect(screen.getByRole('button', { name: /sign out/i })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Nonaktifkan akun' })).toBeTruthy()
  })

  it('does not offer raw session id input', async () => {
    renderPage()

    await screen.findByText(EMAIL)
    expect(screen.queryByLabelText(/session id/i)).toBeNull()
  })
})

describe('DeactivateAccountDialog', () => {
  it('enables the destructive confirm only after the exact confirmation phrase', async () => {
    const user = userEvent.setup()
    renderDialog()

    await user.click(screen.getByRole('button', { name: 'Nonaktifkan akun' }))
    const input = screen.getByLabelText(/ketik/i)
    const confirm = screen.getByRole('button', { name: 'Nonaktifkan akun permanen' })

    expect(confirm).toHaveProperty('disabled', true)

    await user.type(input, 'nonaktif')
    expect(confirm).toHaveProperty('disabled', true)

    await user.type(input, 'kan')
    expect(confirm).toHaveProperty('disabled', false)
  })

  it('deactivates with an idempotency key and redirects to login on success', async () => {
    const user = userEvent.setup()
    vi.mocked(deactivateAccount).mockResolvedValue({
      status: 'deactivated',
      retention_days: 30,
    })
    renderDialog()

    await user.click(screen.getByRole('button', { name: 'Nonaktifkan akun' }))
    await user.type(screen.getByLabelText(/ketik/i), 'NONAKTIFKAN')
    await user.click(screen.getByRole('button', { name: 'Nonaktifkan akun permanen' }))

    await waitFor(() => {
      expect(deactivateAccount).toHaveBeenCalledWith(expect.stringMatching(/^[0-9a-f-]{36}$/))
    })
    await waitFor(() => {
      expect(replaceMock).toHaveBeenCalledWith('/login')
    })
  })

  it('reports the sole owner conflict without redirecting', async () => {
    const user = userEvent.setup()
    vi.mocked(deactivateAccount).mockRejectedValue(
      Object.assign(new Error('Transfer workspace ownership before deactivating'), {
        name: 'BffError',
        status: 409,
        code: 'ACCOUNT_OWNERSHIP_CONFLICT',
      }),
    )
    renderDialog()

    await user.click(screen.getByRole('button', { name: 'Nonaktifkan akun' }))
    await user.type(screen.getByLabelText(/ketik/i), 'NONAKTIFKAN')
    await user.click(screen.getByRole('button', { name: 'Nonaktifkan akun permanen' }))

    expect(await screen.findByText(/transfer workspace ownership/i)).toBeTruthy()
    expect(replaceMock).not.toHaveBeenCalled()
  })
})
