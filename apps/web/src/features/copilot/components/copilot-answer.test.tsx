import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { useCurrentWorkspaceMock, useCopilotAnswerMock, mutateMock, resetMock } = vi.hoisted(
  () => ({
    useCurrentWorkspaceMock: vi.fn(),
    useCopilotAnswerMock: vi.fn(),
    mutateMock: vi.fn(),
    resetMock: vi.fn(),
  }),
)

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-copilot-answer', () => ({
  useCopilotAnswer: useCopilotAnswerMock,
}))

import { CopilotAnswer } from './copilot-answer'

function mockMutation(overrides: Record<string, unknown> = {}) {
  useCopilotAnswerMock.mockReturnValue({
    mutate: mutateMock,
    reset: resetMock,
    isPending: false,
    data: undefined,
    error: null,
    ...overrides,
  })
}

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  mockMutation()
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('CopilotAnswer', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<CopilotAnswer />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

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
    mockMutation({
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
    mockMutation({
      data: {
        status: 'answered',
        answer: 'Stok tersedia untuk dijual',
        limit: 'supplied_sources_only',
        sources: ['4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60', '9d8c7b6a-5f4e-3d2c-1b0a-9f8e7d6c5b4a'],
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
    mockMutation({ error: new Error('No evidence available') })
    render(<CopilotAnswer />)
    expect(screen.getByText(/bukti belum cukup/i)).toBeTruthy()
  })

  it('records submitted questions in Percakapan terakhir', async () => {
    const user = userEvent.setup()
    render(<CopilotAnswer />)
    await user.type(screen.getByLabelText('Pertanyaan'), 'Apa kebijakan retur barang?')
    await user.click(screen.getByRole('button', { name: /tanya copilot/i }))
    expect(screen.getByText('Percakapan terakhir')).toBeTruthy()
    const historyRegion = screen.getByRole('complementary', { name: /percakapan terakhir/i })
    expect(
      within(historyRegion).getByText('Apa kebijakan retur barang?'),
    ).toBeTruthy()
  })

  it('does not show Percakapan terakhir before any question is asked', () => {
    render(<CopilotAnswer />)
    expect(screen.queryByText('Percakapan terakhir')).toBeNull()
  })

  it('reruns a prior question with fresh source verification when selected from history', async () => {
    const user = userEvent.setup()
    render(<CopilotAnswer />)
    await user.type(screen.getByLabelText('Pertanyaan'), 'Apa kebijakan retur barang?')
    await user.click(screen.getByRole('button', { name: /tanya copilot/i }))
    expect(mutateMock).toHaveBeenCalledTimes(1)
    mutateMock.mockClear()
    await user.click(screen.getByRole('button', { name: /Apa kebijakan retur barang\?/i }))
    expect(mutateMock).toHaveBeenCalledTimes(1)
    expect(mutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          question: 'Apa kebijakan retur barang?',
          subject: 'retur',
        }),
      }),
    )
  })

  it('resets conversation history and mutation when the workspace changes', async () => {
    const user = userEvent.setup()
    const { rerender } = render(<CopilotAnswer />)
    await user.type(screen.getByLabelText('Pertanyaan'), 'Apa kebijakan retur barang?')
    await user.click(screen.getByRole('button', { name: /tanya copilot/i }))
    expect(screen.getByText('Percakapan terakhir')).toBeTruthy()

    useCurrentWorkspaceMock.mockReturnValue({
      data: { name: 'Toko Baru', workspace_slug: 'toko-baru' },
      isLoading: false,
      error: null,
    })
    rerender(<CopilotAnswer />)

    expect(screen.queryByText('Percakapan terakhir')).toBeNull()
    expect(resetMock).toHaveBeenCalled()
  })

  it('does not display a stale answer when the mutation has an error', () => {
    mockMutation({
      data: {
        status: 'answered',
        answer: 'Jawaban lama yang sudah tidak berlaku',
        limit: 'supplied_sources_only',
        sources: ['4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'],
        citations: [],
      },
      error: new Error('No evidence available'),
    })
    render(<CopilotAnswer />)
    expect(screen.queryByText('Jawaban lama yang sudah tidak berlaku')).toBeNull()
    expect(screen.getByText(/bukti belum cukup/i)).toBeTruthy()
  })

  it('shows loading feedback while the answer is pending', () => {
    mockMutation({ isPending: true })
    render(<CopilotAnswer />)
    expect(screen.getByRole('button', { name: /mencari bukti/i })).toBeTruthy()
  })

  it('offers a safe retry that resubmits the same question after an error', async () => {
    const user = userEvent.setup()
    mockMutation({ error: new Error('No evidence available') })
    render(<CopilotAnswer />)
    await user.type(screen.getByLabelText('Pertanyaan'), 'Apa kebijakan retur barang?')
    const retryButton = screen.getByRole('button', { name: /coba lagi/i })
    await user.click(retryButton)
    expect(mutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          question: 'Apa kebijakan retur barang?',
        }),
        idempotencyKey: expect.any(String),
      }),
    )
  })

  it('keeps the subject for follow-up questions on the same topic', async () => {
    const user = userEvent.setup()
    render(<CopilotAnswer />)
    const subjectInput = screen.getByLabelText('Subjek')
    await user.clear(subjectInput)
    await user.type(subjectInput, 'pengiriman')
    await user.type(screen.getByLabelText('Pertanyaan'), 'Berapa lama pengiriman?')
    await user.click(screen.getByRole('button', { name: /tanya copilot/i }))
    expect(mutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          subject: 'pengiriman',
          question: 'Berapa lama pengiriman?',
        }),
      }),
    )
    expect(screen.getByLabelText('Subjek')).toHaveProperty('value', 'pengiriman')
  })

  it('shows a validation error for a question that is too short', async () => {
    const user = userEvent.setup()
    render(<CopilotAnswer />)
    await user.type(screen.getByLabelText('Pertanyaan'), 'ab')
    await user.click(screen.getByRole('button', { name: /tanya copilot/i }))
    expect(screen.getByText(/pertanyaan tidak valid/i)).toBeTruthy()
    expect(mutateMock).not.toHaveBeenCalled()
  })
})
