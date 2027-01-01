import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useKnowledgeDocumentsMock,
  useKnowledgeSourceMock,
  useKnowledgeVersionsMock,
  publishMutateMock,
  archiveMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useKnowledgeDocumentsMock: vi.fn(),
  useKnowledgeSourceMock: vi.fn(),
  useKnowledgeVersionsMock: vi.fn(),
  publishMutateMock: vi.fn(),
  archiveMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-knowledge', () => ({
  useKnowledgeDocuments: useKnowledgeDocumentsMock,
  useKnowledgeSource: useKnowledgeSourceMock,
  useKnowledgeVersions: useKnowledgeVersionsMock,
  usePublishKnowledgeRevision: () => ({ mutate: publishMutateMock, isPending: false }),
  useArchiveKnowledgeVersion: () => ({ mutate: archiveMutateMock, isPending: false }),
}))

import { KnowledgePage } from './knowledge-page'

vi.mock('./knowledge-upload', () => ({
  KnowledgeUpload: () => <input type="file" aria-label="Berkas sumber" />,
}))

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

function workspaceOk(role = 'owner') {
  useCurrentWorkspaceMock.mockReturnValue({
    data: {
      name: 'Toko Maju',
      workspace_slug: 'toko-maju',
      membership_role: role,
      membership_status: 'active',
    },
    isLoading: false,
    error: null,
  })
}

function workspaceWithoutRole() {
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
  useKnowledgeVersionsMock.mockReturnValue({
    data: { items: [] },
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
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<KnowledgePage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('shows a loading state while the workspace resolves', () => {
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, isLoading: true, error: null })
    render(<KnowledgePage />)
    expect(screen.getByRole('status').textContent).toMatch(/memuat bisnis/i)
  })

  it('shows an error state when no active workspace is available', () => {
    useCurrentWorkspaceMock.mockReturnValue({
      data: undefined,
      isLoading: false,
      error: new Error('no workspace'),
    })
    render(<KnowledgePage />)
    expect(screen.getByText('Bisnis belum dapat dimuat')).toBeTruthy()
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

  it('shows version history and archives a superseded version after confirmation', async () => {
    const user = userEvent.setup()
    useKnowledgeVersionsMock.mockReturnValue({
      data: {
        items: [
          {
            version_id: VERSION_ID,
            version: 3,
            active: true,
            published_at: '2026-01-02T03:04:05+00:00',
            digest: 'a'.repeat(64),
            archived_at: null,
          },
          {
            version_id: '9d8c7b6a-5f4e-3d2c-1b0a-9f8e7d6c5b4a',
            version: 2,
            active: false,
            published_at: '2026-01-01T03:04:05+00:00',
            digest: 'b'.repeat(64),
            archived_at: null,
          },
        ],
      },
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    })
    render(<KnowledgePage />)
    await user.click(screen.getByRole('button', { name: /riwayat/i }))
    expect(await screen.findByText('Aktif')).toBeTruthy()
    const archiveButtons = await screen.findAllByRole('button', { name: /arsipkan/i })
    await user.click(archiveButtons[1] as HTMLElement)
    await user.click(await screen.findByRole('button', { name: /ya, arsipkan/i }))
    expect(archiveMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          document_id: DOCUMENT_ID,
          version_id: '9d8c7b6a-5f4e-3d2c-1b0a-9f8e7d6c5b4a',
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('validates the publish form before calling the mutation', async () => {
    const user = userEvent.setup()
    render(<KnowledgePage />)
    await user.click(screen.getByRole('button', { name: /terbitkan revisi/i }))
    expect(await screen.findByText('Subjek wajib diisi')).toBeTruthy()
    expect(publishMutateMock).not.toHaveBeenCalled()
  })

  it('reuses the publication identity on retry and renews it for changed text', async () => {
    const user = userEvent.setup()
    render(<KnowledgePage />)
    await user.type(screen.getByLabelText('Subjek'), 'retur')
    await user.type(screen.getByLabelText('Isi dokumen'), 'Nota')
    const publish = screen.getByRole('button', { name: /terbitkan revisi/i })
    await user.click(publish)
    await user.click(publish)
    const first = publishMutateMock.mock.calls[0]?.[0]
    expect(publishMutateMock.mock.calls[1]?.[0]).toEqual(first)
    await user.type(screen.getByLabelText('Isi dokumen'), ' asli')
    await user.click(publish)
    expect(publishMutateMock.mock.calls[2]?.[0].idempotencyKey).not.toBe(first.idempotencyKey)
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

describe('KnowledgePage workspace role gate', () => {
  it('allows the owner role to read documents and publish', () => {
    workspaceOk('owner')
    render(<KnowledgePage />)
    expect(screen.getByText('panduan retur')).toBeTruthy()
    expect(screen.getByRole('button', { name: /terbitkan revisi/i })).toBeTruthy()
    expect(screen.getByRole('button', { name: /^cari$/i })).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith('toko-maju', expect.anything())
  })

  it('allows the editor role to read documents and publish', () => {
    workspaceOk('editor')
    render(<KnowledgePage />)
    expect(screen.getByText('panduan retur')).toBeTruthy()
    expect(screen.getByRole('button', { name: /terbitkan revisi/i })).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith('toko-maju', expect.anything())
  })

  it('allows the verified USER role to read documents and publish', () => {
    workspaceOk('USER')
    render(<KnowledgePage />)
    expect(screen.getByText('panduan retur')).toBeTruthy()
    expect(screen.getByRole('button', { name: /terbitkan revisi/i })).toBeTruthy()
    expect(screen.getByRole('button', { name: /^cari$/i })).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith('toko-maju', expect.anything())
  })

  it('allows the lowercase user role record to read documents', () => {
    workspaceOk('user')
    render(<KnowledgePage />)
    expect(screen.getByText('panduan retur')).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith('toko-maju', expect.anything())
  })

  it('denies reads, search and the publish form for a viewer role', () => {
    workspaceOk('viewer')
    render(<KnowledgePage />)

    expect(screen.getByText('Akses pengetahuan tidak tersedia')).toBeTruthy()
    expect(screen.queryByText('panduan retur')).toBeNull()
    expect(screen.queryByRole('button', { name: /terbitkan revisi/i })).toBeNull()
    expect(screen.queryByRole('button', { name: /^cari$/i })).toBeNull()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith(undefined, expect.anything())
    const readSlugs = [
      ...useKnowledgeDocumentsMock.mock.calls.map((call) => call[0]),
      ...useKnowledgeSourceMock.mock.calls.map((call) => call[1]),
      ...useKnowledgeVersionsMock.mock.calls.map((call) => call[1]),
    ]
    expect(readSlugs.every((slug) => slug === undefined)).toBe(true)
  })

  it('blocks an inactive editor before loading the library', () => {
    useCurrentWorkspaceMock.mockReturnValue({
      data: {
        workspace_slug: 'toko-maju',
        membership_role: 'editor',
        membership_status: 'inactive',
      },
    })
    render(<KnowledgePage />)
    expect(screen.queryByLabelText('Berkas sumber')).toBeNull()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith(undefined, expect.anything())
  })

  it('fails closed when the membership role is missing', () => {
    workspaceWithoutRole()
    render(<KnowledgePage />)
    expect(screen.getByText('Akses pengetahuan tidak tersedia')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /terbitkan revisi/i })).toBeNull()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith(undefined, expect.anything())
  })

  it('fails closed for a lowercase admin role', () => {
    workspaceOk('admin')
    render(<KnowledgePage />)
    expect(screen.getByText('Akses pengetahuan tidak tersedia')).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith(undefined, expect.anything())
  })

  it('fails closed for the uppercase ADMIN role', () => {
    workspaceOk('ADMIN')
    render(<KnowledgePage />)
    expect(screen.getByText('Akses pengetahuan tidak tersedia')).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenCalledWith(undefined, expect.anything())
  })

  it('clears a draft when the active workspace changes', async () => {
    const user = userEvent.setup()
    const { rerender } = render(<KnowledgePage />)

    await user.type(screen.getByLabelText('Subjek'), 'panduan retur baru')
    await user.type(screen.getByLabelText('Isi dokumen'), 'Isi untuk toko maju')
    expect((screen.getByLabelText('Subjek') as HTMLInputElement).value).toBe('panduan retur baru')

    useCurrentWorkspaceMock.mockReturnValue({
      data: {
        name: 'Toko Lain',
        workspace_slug: 'toko-lain',
        membership_role: 'owner',
        membership_status: 'active',
      },
      isLoading: false,
      error: null,
    })
    rerender(<KnowledgePage />)

    expect((screen.getByLabelText('Subjek') as HTMLInputElement).value).toBe('')
    expect((screen.getByLabelText(/ID dokumen/i) as HTMLInputElement).value).toBe('')
    expect((screen.getByLabelText('Isi dokumen') as HTMLTextAreaElement).value).toBe('')
    expect(useKnowledgeDocumentsMock).toHaveBeenLastCalledWith('toko-lain', expect.anything())
  })

  it('stops reading and hides the form when the role loses access', async () => {
    const user = userEvent.setup()
    const { rerender } = render(<KnowledgePage />)

    await user.type(screen.getByLabelText('Subjek'), 'draf pemilik')
    workspaceOk('viewer')
    rerender(<KnowledgePage />)

    expect(screen.getByText('Akses pengetahuan tidak tersedia')).toBeTruthy()
    expect(useKnowledgeDocumentsMock).toHaveBeenLastCalledWith(undefined, expect.anything())
    expect(screen.queryByLabelText('Subjek')).toBeNull()

    workspaceOk('owner')
    rerender(<KnowledgePage />)

    expect(useKnowledgeDocumentsMock).toHaveBeenLastCalledWith('toko-maju', expect.anything())
    expect(screen.getByLabelText('Subjek')).toBeTruthy()
    expect((screen.getByLabelText('Subjek') as HTMLInputElement).value).toBe('')
  })
})
