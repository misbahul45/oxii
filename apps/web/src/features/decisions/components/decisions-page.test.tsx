import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useProposalsMock,
  useReauthMock,
  useApproveMock,
  useRevisionMock,
  reauthMutateMock,
  approveMutateMock,
  revisionMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useProposalsMock: vi.fn(),
  useReauthMock: vi.fn(),
  useApproveMock: vi.fn(),
  useRevisionMock: vi.fn(),
  reauthMutateMock: vi.fn(),
  approveMutateMock: vi.fn(),
  revisionMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-decisions', () => ({
  useProposals: useProposalsMock,
  useReauthenticate: useReauthMock,
  useApproveDecision: useApproveMock,
  useRequestRevision: useRevisionMock,
}))

import { DecisionsPage } from './decisions-page'

const ACTION_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useProposalsMock.mockReturnValue({
    data: {
      items: [
        {
          id: ACTION_ID,
          is_proposer: false,
          payload_sha256: 'a'.repeat(64),
          high_risk: true,
          kind: 'price_change',
          status: 'proposed',
          version: 1,
          amount: 15000,
          reason: 'Promo',
          policy_version: '1',
          created_at: '2027-01-01T00:00:00+00:00',
        },
      ],
      decisions: [],
    },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  })
  useReauthMock.mockReturnValue({ mutate: reauthMutateMock, isPending: false })
  useApproveMock.mockReturnValue({ mutate: approveMutateMock, isPending: false })
  useRevisionMock.mockReturnValue({ mutate: revisionMutateMock, isPending: false })
})

afterEach(() => cleanup())

describe('DecisionsPage', () => {
  it('prevents a second action while the previous decision is being saved', () => {
    useApproveMock.mockReturnValue({ mutate: approveMutateMock, isPending: true })
    render(<DecisionsPage />)
    for (const name of ['Setujui', 'Minta revisi', 'Tolak usulan']) {
      expect(screen.getByRole<HTMLButtonElement>('button', { name }).disabled).toBe(true)
    }
  })

  it('clears unsent text when switching between rejection and revision', async () => {
    render(<DecisionsPage />)
    await userEvent.click(screen.getByRole('button', { name: 'Tolak usulan' }))
    await userEvent.type(screen.getByLabelText('Alasan penolakan'), 'Batal')
    await userEvent.click(screen.getByRole('button', { name: 'Minta revisi' }))
    expect(screen.getByLabelText<HTMLTextAreaElement>('Alasan revisi').value).toBe('')
  })

  it('binds a rejection to the visible version without granting approval', async () => {
    render(<DecisionsPage />)
    await userEvent.click(screen.getByRole('button', { name: 'Tolak usulan' }))
    await userEvent.click(screen.getByRole('button', { name: 'Konfirmasi penolakan' }))
    expect(approveMutateMock).not.toHaveBeenCalled()
    await userEvent.type(screen.getByLabelText('Alasan penolakan'), 'Harga terlalu rendah')
    await userEvent.click(screen.getByRole('button', { name: 'Konfirmasi penolakan' }))
    expect(approveMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          decision: 'rejected',
          rejection_reason: 'Harga terlalu rendah',
          reviewed_sha256: 'a'.repeat(64),
          expected_version: 1,
        }),
      }),
      expect.anything(),
    )
  })
  it('lists proposed actions and opens the approve dialog', async () => {
    render(<DecisionsPage />)
    expect(screen.getByText('Promo')).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Setujui' }))
    expect(await screen.findByText('Konfirmasi persetujuan')).toBeTruthy()
  })

  it('opens the revision dialog and submits a reason', async () => {
    render(<DecisionsPage />)
    await userEvent.click(screen.getByRole('button', { name: 'Minta revisi' }))
    const reasonInput = await screen.findByLabelText('Alasan revisi')
    await userEvent.type(reasonInput, 'Tambahkan justifikasi')
    await userEvent.click(screen.getByRole('button', { name: 'Kirim permintaan revisi' }))
    expect(revisionMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        actionId: ACTION_ID,
        body: expect.objectContaining({ reason: 'Tambahkan justifikasi', expected_version: 1 }),
      }),
      expect.anything(),
    )
  })

  it('requires a password before approving', async () => {
    render(<DecisionsPage />)
    await userEvent.click(screen.getByRole('button', { name: 'Setujui' }))
    const passwordInput = await screen.findByLabelText(/Kata sandi/)
    await userEvent.type(passwordInput, 'rahasia')
    await userEvent.click(screen.getByRole('button', { name: 'Setujui usulan' }))
    expect(reauthMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({ password: 'rahasia', workspace_slug: 'toko-maju' }),
      }),
      expect.anything(),
    )
  })
})
