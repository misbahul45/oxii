import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { useCurrentWorkspaceMock, useDraftMock, useReviewMock, draftMutateMock, reviewMutateMock } =
  vi.hoisted(() => ({
    useCurrentWorkspaceMock: vi.fn(),
    useDraftMock: vi.fn(),
    useReviewMock: vi.fn(),
    draftMutateMock: vi.fn(),
    reviewMutateMock: vi.fn(),
  }))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-learning', () => ({
  useDraftHypothesis: useDraftMock,
  useReviewHypothesis: useReviewMock,
}))

import { LearningPage } from './learning-page'

const OUTCOME_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const HYPOTHESIS_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useDraftMock.mockReturnValue({
    mutate: draftMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useReviewMock.mockReturnValue({
    mutate: reviewMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('LearningPage', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<LearningPage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('drafts a hypothesis from a completed outcome evaluation', async () => {
    const user = userEvent.setup()
    render(<LearningPage />)
    await user.type(screen.getByLabelText('ID hasil evaluasi'), OUTCOME_ID)
    await user.type(screen.getByLabelText('Versi sumber yang diharapkan'), '2')
    await user.type(
      screen.getByLabelText('Teks hipotesis'),
      'Prompt ringkas menaikkan ketepatan sitasi',
    )
    await user.click(screen.getByRole('button', { name: /buat hipotesis/i }))
    expect(draftMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          outcome_id: OUTCOME_ID,
          expected_version: 2,
          text: 'Prompt ringkas menaikkan ketepatan sitasi',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('reviews the drafted hypothesis without changing production policy', async () => {
    const user = userEvent.setup()
    useDraftMock.mockReturnValue({
      mutate: draftMutateMock,
      isPending: false,
      error: null,
      data: {
        hypothesis_id: HYPOTHESIS_ID,
        outcome_id: OUTCOME_ID,
        source_version: 2,
        author_id: '3c4d5e6f-7a8b-4c9d-0e1f-2a3b4c5d6e7f',
        text: 'Prompt ringkas menaikkan ketepatan sitasi',
        status: 'proposed',
        policy_version: '3',
      },
    })
    render(<LearningPage />)
    expect(screen.getByText(/kebijakan produksi yang aktif tidak berubah/i)).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /terima hipotesis/i }))
    expect(reviewMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        hypothesisId: HYPOTHESIS_ID,
        body: expect.objectContaining({ workspace_slug: 'toko-maju', decision: 'accept' }),
        idempotencyKey: expect.any(String),
      }),
    )
  })
})
