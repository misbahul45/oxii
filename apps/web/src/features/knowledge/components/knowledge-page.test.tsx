import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useKnowledgeDocumentsMock,
  useKnowledgeSourceMock,
  publishMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useKnowledgeDocumentsMock: vi.fn(),
  useKnowledgeSourceMock: vi.fn(),
  publishMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-knowledge', () => ({
  useKnowledgeDocuments: useKnowledgeDocumentsMock,
  useKnowledgeSource: useKnowledgeSourceMock,
  usePublishKnowledgeRevision: () => ({ mutate: publishMutateMock, isPending: false }),
}))

import { KnowledgePage } from './knowledge-page'

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
vi.stubGlobal('ResizeObserver', ResizeObserverStub)

const DOCUMENT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const VERSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'

const SAMPLE_ITEM = {
  document_id: DOCUMENT_ID,
  version_id: VERSION_ID,
  subject: 'panduan retur',
  version: 3,
  published_at: '2026-01-02T03:04:05+00:00',
  digest: 'a'.repeat(64),
  excerpt: 'Retur barang berlaku maksimal 7 hari',
}

function workspaceOk() {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
}

function documentsResult(overrides: Record<string, unknown>) {
  useKnowledgeDocumentsMock.mockReturnValue({
    data: { items: [SAMPLE_ITEM], limit: 20, offset: 0 },
    isLoading: false,
    isFetching: false,
    error: null,
    refetch: vi.fn(),
    ...overrides,
  })
}

beforeEach(() => {
  workspaceOk()
  documentsResult({})
  useKnowledgeSourceMock.mockReturnValue({
    data: undefined,
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('KnowledgePage', () => {
  it('shows a loading state while the workspace resolves', () => {
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, isLoading: true, error: null })
    render(<KnowledgePage />)
    expect(screen.getByRole('status').textContent).toMatch(/memuat ruang kerja/i)
  })

  it('shows an error state when no active workspace is available', () => {
    useCurrentWorkspaceMock.mockReturnValue({
      data: undefined,
      isLoading: false,
      error: new Error('no workspace'),
    })
    render(<KnowledgePage />)
    expect(screen.getByText('Ruang kerja aktif tidak tersedia')).toBeTruthy()
  })

  it('renders document rows and opens the source dialog on click', async () => {
    const user = userEvent.setup()
    useKnowledgeSourceMock.mockReturnValue({
      data: {
        document_id: DOCUMENT_ID,
        version_id: VERSION_ID,
        subject: 'panduan retur',
        version: 3,
        published_at: '2026-01-02T03:04:05+00:00',
        digest: 'a'.repeat(64),
        content: 'Isi lengkap panduan retur.',
        archived_at: null,
      },
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    render(<KnowledgePage />)

    expect(screen.getByText('panduan retur')).toBeTruthy()
    expect(screen.getByText('v3')).toBeTruthy()
    expect(screen.getByText(/Retur barang berlaku maksimal 7 hari/)).toBeTruthy()

    await user.click(screen.getByRole('button', { name: /sumber/i }))
    expect(await screen.findByText('Isi lengkap panduan retur.')).toBeTruthy()
  })

  it('shows the empty state when no documents are published', () => {
    documentsResult({ data: { items: [], limit: 20, offset: 0 } })
    render(<KnowledgePage />)
    expect(screen.getByText('Belum ada dokumen terbit')).toBeTruthy()
  })

  it('shows an error state with retry when listing fails', () => {
    documentsResult({ data: undefined, error: new Error('backend down') })
    render(<KnowledgePage />)
    expect(screen.getByText('Dokumen tidak dapat dimuat')).toBeTruthy()
    expect(screen.getByRole('button', { name: /try again/i })).toBeTruthy()
  })

  it('validates the publish form before calling the mutation', async () => {
    const user = userEvent.setup()
    render(<KnowledgePage />)
    await user.click(screen.getByRole('button', { name: /terbitkan revisi/i }))
    expect(await screen.findByText('Subjek wajib diisi')).toBeTruthy()
    expect(publishMutateMock).not.toHaveBeenCalled()
  })

  it('prefills the publish form from the Revisi action and submits a valid revision', async () => {
    const user = userEvent.setup()
    render(<KnowledgePage />)
    await user.click(screen.getByRole('button', { name: /^revisi$/i }))
    const subjectInput = screen.getByLabelText('Subjek') as HTMLInputElement
    const documentInput = screen.getByLabelText(/ID dokumen/i) as HTMLInputElement
    const versionInput = screen.getByLabelText('Versi') as HTMLInputElement
    expect(subjectInput.value).toBe('panduan retur')
    expect(documentInput.value).toBe(DOCUMENT_ID)
    expect(versionInput.value).toBe('4')

    await user.type(screen.getByLabelText('Isi dokumen'), 'Isi revisi baru')
    await user.click(screen.getByRole('button', { name: /terbitkan revisi/i }))
    expect(publishMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          document_id: DOCUMENT_ID,
          subject: 'panduan retur',
          version: 4,
          content: 'Isi revisi baru',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })
})
