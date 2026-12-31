import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useProposeMock,
  useCancelMock,
  proposeMutateMock,
  cancelMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useProposeMock: vi.fn(),
  useCancelMock: vi.fn(),
  proposeMutateMock: vi.fn(),
  cancelMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-actions', () => ({
  useProposePriceChange: useProposeMock,
  useCancelAction: useCancelMock,
}))

import { ActionCenter } from './action-center'

const ACTION_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'
const PRODUCT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useProposeMock.mockReturnValue({
    mutate: proposeMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useCancelMock.mockReturnValue({
    mutate: cancelMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ActionCenter', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<ActionCenter />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('submits a price proposal without mutating the product price', async () => {
    const user = userEvent.setup()
    render(<ActionCenter />)
    await user.type(screen.getByLabelText('ID produk'), PRODUCT_ID)
    await user.type(screen.getByLabelText('Harga usulan'), '15000')
    await user.type(screen.getByLabelText('Alasan'), 'Menyesuaikan margin')
    await user.type(screen.getByLabelText('Versi harga saat ini'), '2')
    await user.click(screen.getByRole('button', { name: /buat usulan/i }))
    expect(proposeMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          product_id: PRODUCT_ID,
          amount: 15000,
          reason: 'Menyesuaikan margin',
          expected_version: 2,
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('shows the created proposal and cancels it after confirmation', async () => {
    const user = userEvent.setup()
    useProposeMock.mockReturnValue({
      mutate: proposeMutateMock,
      isPending: false,
      error: null,
      data: {
        action_id: ACTION_ID,
        workspace_slug: 'toko-maju',
        status: 'proposed',
        version: 1,
        amount: 15000,
        reason: 'Menyesuaikan margin',
        policy_version: '3',
        created_at: '2026-01-02T03:04:05+00:00',
      },
    })
    render(<ActionCenter />)
    expect(screen.getByText(/usulan dibuat tanpa mengubah harga produk/i)).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /^batalkan usulan$/i }))
    await user.type(screen.getByLabelText('Alasan pembatalan'), 'Harga ditinjau ulang')
    await user.click(screen.getByRole('button', { name: /ya, batalkan/i }))
    expect(cancelMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          expected_version: 1,
          reason: 'Harga ditinjau ulang',
        }),
        actionId: ACTION_ID,
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('validates required fields before submitting', async () => {
    const user = userEvent.setup()
    render(<ActionCenter />)
    await user.click(screen.getByRole('button', { name: /buat usulan/i }))
    expect(await screen.findByText('ID produk tidak valid')).toBeTruthy()
    expect(proposeMutateMock).not.toHaveBeenCalled()
  })
})
