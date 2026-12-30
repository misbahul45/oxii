import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { useCurrentWorkspaceMock, useCopilotAnswerMock, mutateMock } = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useCopilotAnswerMock: vi.fn(),
  mutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-copilot-answer', () => ({
  useCopilotAnswer: useCopilotAnswerMock,
}))

import { CopilotAnswer } from './copilot-answer'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useCopilotAnswerMock.mockReturnValue({
    mutate: mutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('CopilotAnswer', () => {
  it('submits a question with the active workspace slug', async () => {
    const user = userEvent.setup()
    render(<CopilotAnswer />)
    await user.type(screen.getByLabelText('Pertanyaan'), 'Apa kebijakan retur barang?')
    await user.click(screen.getByRole('button', { name: /tanya copilot/i }))
    expect(mutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          question: 'Apa kebijakan retur barang?',
          subject: 'retur',
        }),
        idempotencyKey: expect.any(String),
      }),
    )
  })

  it('renders the grounded answer with citation quotes', () => {
    useCopilotAnswerMock.mockReturnValue({
      mutate: mutateMock,
      isPending: false,
      error: null,
      data: {
        status: 'answered',
        answer: 'Retur barang berlaku maksimal 7 hari',
        limit: 'supplied_sources_only',
        sources: ['4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'],
        citations: [
          {
            document_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
            version_id: '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60',
            quote: 'Retur barang berlaku maksimal 7 hari',
          },
        ],
      },
    })
    render(<CopilotAnswer />)
    expect(screen.getByText('Retur barang berlaku maksimal 7 hari')).toBeTruthy()
    expect(screen.getByText(/sumber:/i)).toBeTruthy()
  })

  it('shows the evidence activity timeline from the answer metadata', () => {
    useCopilotAnswerMock.mockReturnValue({
      mutate: mutateMock,
      isPending: false,
      error: null,
      data: {
        status: 'answered',
        answer: 'Stok tersedia untuk dijual',
        limit: 'supplied_sources_only',
        sources: [
          '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60',
          '9d8c7b6a-5f4e-3d2c-1b0a-9f8e7d6c5b4a',
        ],
        citations: [
          {
            document_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
            version_id: '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60',
            quote: 'Stok tersedia untuk dijual',
          },
        ],
      },
    })
    render(<CopilotAnswer />)
    expect(screen.getByText('Aktivitas bukti')).toBeTruthy()
    expect(screen.getByText(/2 sumber aktif ditemukan/i)).toBeTruthy()
    expect(screen.getByText(/1 sitasi terverifikasi/i)).toBeTruthy()
    expect(screen.getByText(/hanya dari sumber yang diberikan/i)).toBeTruthy()
  })

  it('shows an honest insufficient-evidence state on error', () => {
    useCopilotAnswerMock.mockReturnValue({
      mutate: mutateMock,
      isPending: false,
      data: undefined,
      error: new Error('No evidence available'),
    })
    render(<CopilotAnswer />)
    expect(screen.getByText(/bukti belum cukup/i)).toBeTruthy()
  })
})
