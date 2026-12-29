import { afterEach, describe, expect, it, vi } from 'vitest'

const bffRequestMock = vi.hoisted(() => vi.fn())

vi.mock('@/lib/api/bff-client', () => ({
  bffRequest: bffRequestMock,
  BffError: class BffError extends Error {
    readonly status: number
    readonly code: string
    constructor(input: { status: number; code: string; message: string }) {
      super(input.message)
      this.name = 'BffError'
      this.status = input.status
      this.code = input.code
    }
  },
}))

import {
  getKnowledgeSource,
  listKnowledgeDocuments,
  publishKnowledgeRevision,
} from './api/knowledge.api'
import {
  knowledgeDocumentListDataSchema,
  knowledgeDocumentQuerySchema,
  knowledgePublishBodySchema,
  knowledgePublishResultSchema,
  knowledgeSourceSchema,
  knowledgeVersionIdSchema,
  knowledgeVersionQuerySchema,
} from './schemas/knowledge.schema'

const DOCUMENT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const VERSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const DIGEST = 'a'.repeat(64)

const SAMPLE_ITEM = {
  document_id: DOCUMENT_ID,
  version_id: VERSION_ID,
  subject: 'panduan retur',
  version: 3,
  published_at: '2026-01-02T03:04:05+00:00',
  digest: DIGEST,
  excerpt: 'Retur barang berlaku maksimal 7 hari...',
}

const SAMPLE_SOURCE = {
  document_id: DOCUMENT_ID,
  version_id: VERSION_ID,
  subject: 'panduan retur',
  version: 3,
  published_at: '2026-01-02T03:04:05+00:00',
  digest: DIGEST,
  content: 'Isi lengkap panduan retur.',
  archived_at: null,
}

afterEach(() => {
  bffRequestMock.mockReset()
})

describe('knowledge schemas', () => {
  it('applies defaults and enforces strict query params', () => {
    const parsed = knowledgeDocumentQuerySchema.parse({ workspace_slug: 'toko-maju' })
    expect(parsed).toEqual({ workspace_slug: 'toko-maju', q: '', limit: 50, offset: 0 })
    expect(
      knowledgeDocumentQuerySchema.safeParse({ workspace_slug: 'toko-maju', limit: '10' }).success,
    ).toBe(true)
    expect(
      knowledgeDocumentQuerySchema.safeParse({ workspace_slug: 'toko-maju', limit: 51 }).success,
    ).toBe(false)
    expect(
      knowledgeDocumentQuerySchema.safeParse({ workspace_slug: 'toko-maju', q: 'x'.repeat(201) })
        .success,
    ).toBe(false)
    expect(knowledgeDocumentQuerySchema.safeParse({ workspace_slug: 'Bad Slug' }).success).toBe(
      false,
    )
    expect(
      knowledgeDocumentQuerySchema.safeParse({ workspace_slug: 'toko-maju', extra: 'no' }).success,
    ).toBe(false)
  })

  it('validates publish bodies against the backend contract', () => {
    const valid = {
      workspace_slug: 'toko-maju',
      document_id: DOCUMENT_ID,
      subject: 'Panduan Retur',
      version: 4,
      content: 'Isi revisi baru',
    }
    expect(knowledgePublishBodySchema.parse(valid)).toEqual({
      ...valid,
      subject: 'Panduan Retur',
    })
    for (const invalid of [
      { ...valid, document_id: 'not-a-uuid' },
      { ...valid, subject: '   ' },
      { ...valid, subject: 'x'.repeat(151) },
      { ...valid, version: 0 },
      { ...valid, content: '' },
      { ...valid, content: 'x'.repeat(16001) },
      { ...valid, workspace_slug: 'toko-maju', token: 'leak' },
    ]) {
      expect(knowledgePublishBodySchema.safeParse(invalid).success).toBe(false)
    }
  })

  it('requires uuid version ids and workspace slug on version queries', () => {
    expect(knowledgeVersionIdSchema.safeParse(VERSION_ID).success).toBe(true)
    expect(knowledgeVersionIdSchema.safeParse('abc').success).toBe(false)
    expect(knowledgeVersionQuerySchema.safeParse({ workspace_slug: 'toko-maju' }).success).toBe(
      true,
    )
    expect(knowledgeVersionQuerySchema.safeParse({}).success).toBe(false)
  })

  it('parses list, result and source payloads', () => {
    expect(
      knowledgeDocumentListDataSchema.parse({ items: [SAMPLE_ITEM], limit: 50, offset: 0 }),
    ).toEqual({ items: [SAMPLE_ITEM], limit: 50, offset: 0 })
    expect(
      knowledgeDocumentListDataSchema.safeParse({ items: [{ ...SAMPLE_ITEM, digest: 'xyz' }] })
        .success,
    ).toBe(false)
    expect(
      knowledgePublishResultSchema.parse({
        status: 'published',
        subject: 'panduan retur',
        document_id: DOCUMENT_ID,
        version_id: VERSION_ID,
        version: 3,
      }).status,
    ).toBe('published')
    expect(knowledgeSourceSchema.parse(SAMPLE_SOURCE).content).toBe('Isi lengkap panduan retur.')
  })
})

describe('knowledge api', () => {
  it('lists documents through the BFF with query params and parses items', async () => {
    bffRequestMock.mockResolvedValue({ items: [SAMPLE_ITEM], limit: 10, offset: 5 })
    const result = await listKnowledgeDocuments({
      workspaceSlug: 'toko-maju',
      query: 'retur',
      limit: 10,
      offset: 5,
    })
    expect(bffRequestMock).toHaveBeenCalledWith(
      '/bff/knowledge/documents?workspace_slug=toko-maju&q=retur&limit=10&offset=5',
      expect.objectContaining({ method: 'GET', redirectOnUnauthorized: true }),
    )
    expect(result.items).toHaveLength(1)
    expect(result.items[0]?.version_id).toBe(VERSION_ID)
  })

  it('omits empty query from the search string', async () => {
    bffRequestMock.mockResolvedValue({ items: [], limit: 50, offset: 0 })
    await listKnowledgeDocuments({ workspaceSlug: 'toko-maju' })
    expect(bffRequestMock).toHaveBeenCalledWith(
      '/bff/knowledge/documents?workspace_slug=toko-maju',
      expect.anything(),
    )
  })

  it('publishes a revision with an idempotency key and parses the receipt', async () => {
    bffRequestMock.mockResolvedValue({
      status: 'published',
      subject: 'panduan retur',
      document_id: DOCUMENT_ID,
      version_id: VERSION_ID,
      version: 4,
    })
    const result = await publishKnowledgeRevision(
      {
        workspace_slug: 'toko-maju',
        document_id: DOCUMENT_ID,
        subject: 'Panduan Retur',
        version: 4,
        content: 'Isi revisi baru',
      },
      IDEMPOTENCY_KEY,
    )
    expect(bffRequestMock).toHaveBeenCalledWith('/bff/knowledge/requests', {
      method: 'POST',
      body: {
        workspace_slug: 'toko-maju',
        document_id: DOCUMENT_ID,
        subject: 'Panduan Retur',
        version: 4,
        content: 'Isi revisi baru',
      },
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      redirectOnUnauthorized: true,
    })
    expect(result).toEqual({
      status: 'published',
      subject: 'panduan retur',
      document_id: DOCUMENT_ID,
      version_id: VERSION_ID,
      version: 4,
    })
  })

  it('rejects invalid publish bodies before any request', async () => {
    await expect(
      publishKnowledgeRevision(
        {
          workspace_slug: 'toko-maju',
          document_id: 'nope',
          subject: 'Panduan Retur',
          version: 4,
          content: 'Isi',
        },
        IDEMPOTENCY_KEY,
      ),
    ).rejects.toThrow()
    expect(bffRequestMock).not.toHaveBeenCalled()
  })

  it('loads a version source through the BFF', async () => {
    bffRequestMock.mockResolvedValue(SAMPLE_SOURCE)
    const result = await getKnowledgeSource(VERSION_ID, 'toko-maju')
    expect(bffRequestMock).toHaveBeenCalledWith(
      `/bff/knowledge/versions/${VERSION_ID}?workspace_slug=toko-maju`,
      expect.objectContaining({ method: 'GET', redirectOnUnauthorized: true }),
    )
    expect(result.content).toBe('Isi lengkap panduan retur.')
    expect(result.archived_at).toBeNull()
  })

  it('rejects malformed version ids before any request', async () => {
    await expect(getKnowledgeSource('not-a-uuid', 'toko-maju')).rejects.toThrow()
    expect(bffRequestMock).not.toHaveBeenCalled()
  })
})
