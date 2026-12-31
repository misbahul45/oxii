import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useMemoriesMock,
  useKnowledgeDocumentsMock,
  useKnowledgeSourceMock,
  useConfirmMock,
  useRevokeMock,
  confirmMutateMock,
  revokeMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useMemoriesMock: vi.fn(),
  useKnowledgeDocumentsMock: vi.fn(),
  useKnowledgeSourceMock: vi.fn(),
  useConfirmMock: vi.fn(),
  useRevokeMock: vi.fn(),
  confirmMutateMock: vi.fn(),
  revokeMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('@/features/knowledge/hooks/use-knowledge', () => ({
  useKnowledgeDocuments: useKnowledgeDocumentsMock,
  useKnowledgeSource: useKnowledgeSourceMock,
}))
vi.mock('../hooks/use-memory', () => ({
  useMemories: useMemoriesMock,
  useConfirmPreference: useConfirmMock,
  useRevokePreference: useRevokeMock,
}))

import { MemoryPage } from './memory-page'

const MEMORY_ID = '3c4d5e6f-7a8b-4c9d-0e1f-2a3b4c5d6e7f'
const DOCUMENT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const VERSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'
const SOURCE_CONTENT = 'Retur barang berlaku maksimal 7 hari\nSimpan nota pembelian.'

const SAMPLE_DOCUMENT = {
  document_id: DOCUMENT_ID,
  version_id: VERSION_ID,
  subject: 'Panduan retur',
  version: 3,
  published_at: '2026-01-02T03:04:05+00:00',
  digest: 'a'.repeat(64),
  excerpt: 'Retur barang berlaku maksimal 7 hari',
}

const SAMPLE_SOURCE = {
  document_id: DOCUMENT_ID,
  version_id: VERSION_ID,
  subject: 'Panduan retur',
  version: 3,
  published_at: '2026-01-02T03:04:05+00:00',
  digest: 'a'.repeat(64),
  content: SOURCE_CONTENT,
  archived_at: null,
}

function workspaceOk(slug = 'toko-maju') {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: slug },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  })
}

function documentsResult(overrides: Record<string, unknown> = {}) {
  useKnowledgeDocumentsMock.mockReturnValue({
    data: { items: [SAMPLE_DOCUMENT], limit: 50, offset: 0 },
    isLoading: false,
    isFetching: false,
    error: null,
    refetch: vi.fn(),
    ...overrides,
  })
}

type SampleSource = Omit<typeof SAMPLE_SOURCE, 'archived_at'> & {
  archived_at: string | null
}

function sourceResult(source: SampleSource | null = null) {
  useKnowledgeSourceMock.mockImplementation((versionId: string | null) => ({
    data: versionId === VERSION_ID ? source : undefined,
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  }))
}

beforeEach(() => {
  workspaceOk()
  useMemoriesMock.mockReturnValue({
    data: {
      items: [
        {
          id: MEMORY_ID,
          preference: 'Retur barang berlaku maksimal 7 hari',
          version_id: VERSION_ID,
          document_id: DOCUMENT_ID,
          digest: 'a'.repeat(64),
          version: 3,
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
  documentsResult()
  sourceResult()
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

  it('shows Standar Bisnis, management links, and no manual version ID input', () => {
    render(<MemoryPage />)

    expect(screen.getByRole('heading', { level: 1, name: 'Standar Bisnis' })).toBeTruthy()
    expect(
      screen.getByText(
        'Kelola aturan, kebijakan, dan prosedur yang digunakan OXII untuk membantu menjalankan bisnismu.',
      ),
    ).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Kelola revisi' })).toHaveAttribute(
      'href',
      '/knowledge',
    )
    expect(screen.getByRole('link', { name: 'Buka Copilot' })).toHaveAttribute('href', '/copilot')
    expect(screen.queryByLabelText('ID versi sumber')).toBeNull()
    expect(screen.getByRole('option', { name: 'Panduan retur · v3' })).toBeTruthy()
  })

  it('searches active knowledge documents', async () => {
    const user = userEvent.setup()
    render(<MemoryPage />)

    await user.type(screen.getByLabelText('Cari standar'), 'retur')
    await user.click(screen.getByRole('button', { name: /^cari$/i }))

    expect(useKnowledgeDocumentsMock).toHaveBeenLastCalledWith(
      'toko-maju',
      expect.objectContaining({ query: 'retur', limit: 50, offset: 0 }),
    )
  })

  it('selects a subject and version, previews the source, and confirms its exact content', async () => {
    const user = userEvent.setup()
    sourceResult(SAMPLE_SOURCE)
    render(<MemoryPage />)

    await user.selectOptions(screen.getByLabelText('Sumber aktif'), VERSION_ID)

    expect(useKnowledgeSourceMock).toHaveBeenLastCalledWith(VERSION_ID, 'toko-maju')
    const preview = await screen.findByRole('region', { name: 'Pratinjau isi' })
    expect(preview.querySelector('pre')?.textContent).toBe(SOURCE_CONTENT)
    expect(screen.getByLabelText('Preferensi')).toHaveValue(SOURCE_CONTENT)
    expect(screen.getByLabelText('Preferensi')).toHaveAttribute('readonly')

    await user.click(screen.getByRole('button', { name: /konfirmasi preferensi/i }))
    expect(confirmMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          preference: SOURCE_CONTENT,
          version_id: VERSION_ID,
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('does not confirm an archived source', async () => {
    const user = userEvent.setup()
    sourceResult({ ...SAMPLE_SOURCE, archived_at: '2026-01-03T03:04:05+00:00' })
    render(<MemoryPage />)

    await user.selectOptions(screen.getByLabelText('Sumber aktif'), VERSION_ID)
    expect(await screen.findByText(/sumber tidak lagi aktif/i)).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /konfirmasi preferensi/i }))

    expect(confirmMutateMock).not.toHaveBeenCalled()
  })

  it('requires an active source before confirming', async () => {
    const user = userEvent.setup()
    render(<MemoryPage />)

    await user.click(screen.getByRole('button', { name: /konfirmasi preferensi/i }))

    expect(await screen.findByText(/pilih sumber aktif/i)).toBeTruthy()
    expect(confirmMutateMock).not.toHaveBeenCalled()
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
          expected_version: 3,
          correction: 'Preferensi diganti kebijakan baru',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('scopes queries to the workspace and clears the selected source when it changes', async () => {
    const user = userEvent.setup()
    sourceResult(SAMPLE_SOURCE)
    const { rerender } = render(<MemoryPage />)
    await user.selectOptions(screen.getByLabelText('Sumber aktif'), VERSION_ID)
    expect(screen.getByLabelText('Preferensi')).toHaveValue(SOURCE_CONTENT)

    workspaceOk('toko-lain')
    rerender(<MemoryPage />)

    expect(screen.getByLabelText('Preferensi')).toHaveValue('')
    expect(useMemoriesMock).toHaveBeenLastCalledWith('toko-lain')
    expect(useKnowledgeDocumentsMock).toHaveBeenLastCalledWith(
      'toko-lain',
      expect.objectContaining({ query: '' }),
    )
    expect(useKnowledgeSourceMock).toHaveBeenLastCalledWith(null, 'toko-lain')
  })
})
