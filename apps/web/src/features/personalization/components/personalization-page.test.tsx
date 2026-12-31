import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  usePreferencesMock,
  useSaveMock,
  useResetMock,
  saveMutateMock,
  resetMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  usePreferencesMock: vi.fn(),
  useSaveMock: vi.fn(),
  useResetMock: vi.fn(),
  saveMutateMock: vi.fn(),
  resetMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-personalization', () => ({
  usePreferences: usePreferencesMock,
  useSavePreferences: useSaveMock,
  useResetPreferences: useResetMock,
}))

import { PersonalizationPage } from './personalization-page'

const DEFAULT_ORDER = ['overview', 'sales', 'inventory', 'finance', 'proactive', 'learning']

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  usePreferencesMock.mockReturnValue({
    data: {
      user_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
      workspace_slug: 'toko-maju',
      card_order: DEFAULT_ORDER,
      density: 'comfortable',
      version: 1,
    },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  })
  useSaveMock.mockReturnValue({
    mutate: saveMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useResetMock.mockReturnValue({
    mutate: resetMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('PersonalizationPage', () => {
  it('refreshes business context without offering a workspace switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<PersonalizationPage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('reorders cards with keyboard-accessible controls and saves', async () => {
    const user = userEvent.setup()
    render(<PersonalizationPage />)
    await user.click(screen.getByRole('button', { name: /naikkan sales/i }))
    await user.click(screen.getByRole('button', { name: /simpan preferensi/i }))
    expect(saveMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          card_order: ['sales', 'overview', 'inventory', 'finance', 'proactive', 'learning'],
          density: 'comfortable',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('resets to defaults after confirmation without touching business data', async () => {
    const user = userEvent.setup()
    render(<PersonalizationPage />)
    await user.click(screen.getByRole('button', { name: /^atur ulang$/i }))
    await user.click(screen.getByRole('button', { name: /ya, atur ulang/i }))
    expect(resetMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({ workspace_slug: 'toko-maju', expected_version: 1 }),
        idempotencyKey: expect.any(String),
      }),
    )
  })
})
