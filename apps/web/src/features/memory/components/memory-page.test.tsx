import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useMemoriesMock,
  useConfirmMock,
  useRevokeMock,
  confirmMutateMock,
  revokeMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useMemoriesMock: vi.fn(),
  useConfirmMock: vi.fn(),
  useRevokeMock: vi.fn(),
  confirmMutateMock: vi.fn(),
  revokeMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-memory', () => ({
  useMemories: useMemoriesMock,
  useConfirmPreference: useConfirmMock,
  useRevokePreference: useRevokeMock,
}))

import { MemoryPage } from './memory-page'

const MEMORY_ID = '3c4d5e6f-7a8b-4c9d-0e1f-2a3b4c5d6e7f'
const VERSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useMemoriesMock.mockReturnValue({
    data: {
      items: [
        {
          id: MEMORY_ID,
          preference: 'Retur barang berlaku maksimal 7 hari',
          version_id: VERSION_ID,
          document_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
          digest: 'a'.repeat(64),
          version: 1,
          confirmed_at: '2026-01-02T03:04:05+00:00',
          revoked_at: null,
          correction: null,
        },
      ],
    },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  })
  useConfirmMock.mockReturnValue({
    mutate: confirmMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useRevokeMock.mockReturnValue({
    mutate: revokeMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('MemoryPage', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<MemoryPage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('confirms a preference from an active knowledge version', async () => {
    const user = userEvent.setup()
    render(<MemoryPage />)
    await user.type(screen.getByLabelText('ID versi sumber'), VERSION_ID)
    await user.type(screen.getByLabelText('Preferensi'), 'Retur barang berlaku maksimal 7 hari')
    await user.click(screen.getByRole('button', { name: /konfirmasi preferensi/i }))
    expect(confirmMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          preference: 'Retur barang berlaku maksimal 7 hari',
          version_id: VERSION_ID,
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('lists confirmed preferences and revokes one after confirmation', async () => {
    const user = userEvent.setup()
    render(<MemoryPage />)
    expect(screen.getByText('Retur barang berlaku maksimal 7 hari')).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /^cabut$/i }))
    await user.type(screen.getByLabelText('Koreksi'), 'Preferensi diganti kebijakan baru')
    await user.click(screen.getByRole('button', { name: /ya, cabut/i }))
    expect(revokeMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        memoryId: MEMORY_ID,
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          expected_version: 1,
          correction: 'Preferensi diganti kebijakan baru',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })
})
