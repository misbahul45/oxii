import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { useCurrentWorkspaceMock, useReviewMock, useAckMock, reviewMutateMock, ackMutateMock } =
  vi.hoisted(() => ({
    useCurrentWorkspaceMock: vi.fn(),
    useReviewMock: vi.fn(),
    useAckMock: vi.fn(),
    reviewMutateMock: vi.fn(),
    ackMutateMock: vi.fn(),
  }))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-signals', () => ({
  useReviewSignal: useReviewMock,
  useAcknowledgeSignal: useAckMock,
}))

import { SignalsPage } from './signals-page'

const ALERT_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useReviewMock.mockReturnValue({
    mutate: reviewMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useAckMock.mockReturnValue({
    mutate: ackMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('SignalsPage', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<SignalsPage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('reviews a revenue decline signal for comparable periods', async () => {
    const user = userEvent.setup()
    render(<SignalsPage />)
    await user.type(screen.getByLabelText('Awal baseline'), '2026-01-01')
    await user.type(screen.getByLabelText('Akhir baseline'), '2026-01-08')
    await user.type(screen.getByLabelText('Awal periode kini'), '2026-01-08')
    await user.type(screen.getByLabelText('Akhir periode kini'), '2026-01-15')
    await user.click(screen.getByRole('button', { name: /tinjau sinyal/i }))
    expect(reviewMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          baseline_start: '2026-01-01',
          baseline_end: '2026-01-08',
          current_start: '2026-01-08',
          current_end: '2026-01-15',
        }),
        idempotencyKey: expect.any(String),
      }),
    )
  })

  it('shows metric evidence and acknowledges the reviewed signal', async () => {
    const user = userEvent.setup()
    useReviewMock.mockReturnValue({
      mutate: reviewMutateMock,
      isPending: false,
      error: null,
      data: {
        alert_id: ALERT_ID,
        tenant_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
        metric_id: '5e6f7a8b-9c0d-4e1f-2a3b-4c5d6e7f8a9b',
        status: 'reviewed',
        evidence_version: 2,
        baseline_version: 1,
        current_version: 2,
        baseline_start: '2026-01-01',
        baseline_end: '2026-01-08',
        current_start: '2026-01-08',
        current_end: '2026-01-15',
        baseline_value: 100000,
        current_value: 80000,
        change: -20000,
        timezone: 'Asia/Jakarta',
        currency: 'IDR',
      },
    })
    render(<SignalsPage />)
    expect(screen.getByText(/100000/)).toBeTruthy()
    expect(screen.getByText(/-20000/)).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /^akui sinyal$/i }))
    await user.type(screen.getByLabelText('Alasan pengakuan'), 'Sudah ditinjau pemilik')
    await user.click(screen.getByRole('button', { name: /ya, akui/i }))
    expect(ackMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        alertId: ALERT_ID,
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          expected_version: 2,
          reason: 'Sudah ditinjau pemilik',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })
})
