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
  confirmImport,
  getImportDetail,
  getImportPreview,
  listImports,
  previewImport,
} from './api/import-sync.api'
import {
  defaultMapping,
  formatImportState,
  formatRowError,
  parseCsv,
  previewSummary,
  summarizeRows,
} from './lib/import-sync-format'
import {
  confirmImportBodySchema,
  previewImportBodySchema,
  type ImportPreview,
} from './schemas/import-sync.schema'

const SLUG = 'toko-maju'
const IMPORT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'

const PREVIEW: ImportPreview = {
  status: 'validated',
  import_id: IMPORT_ID,
  source_name: 'catalog.csv',
  connection_id: null,
  mapping: { sku: 'sku', name: 'name', price: 'price' },
  file_checksum: 'abc',
  summary: { total: 2, valid: 1, conflicts: 1 },
  version: 1,
  reason: null,
  confirmed_at: null,
  rows: [
    {
      row_id: null,
      import_id: IMPORT_ID,
      row_number: 1,
      source_key: 'SKU-1',
      state: 'valid',
      validation_errors: [],
      target_id: null,
    },
    {
      row_id: null,
      import_id: IMPORT_ID,
      row_number: 2,
      source_key: 'SKU-1',
      state: 'conflict',
      validation_errors: ['duplicate_sku_in_file'],
      target_id: null,
    },
  ],
}

afterEach(() => {
  bffRequestMock.mockReset()
})

describe('import-sync schemas', () => {
  it('validates preview body', () => {
    const parsed = previewImportBodySchema.parse({
      workspace_slug: SLUG,
      source_name: 'catalog.csv',
      mapping: { sku: 'sku' },
      rows: [{ sku: 'SKU-1' }],
    })
    expect(parsed.rows).toHaveLength(1)
    expect(
      previewImportBodySchema.safeParse({
        workspace_slug: SLUG,
        source_name: 'catalog.csv',
        mapping: {},
        rows: [{ sku: 'SKU-1' }],
      }).success,
    ).toBe(false)
    expect(
      previewImportBodySchema.safeParse({
        workspace_slug: SLUG,
        source_name: 'catalog.csv',
        mapping: { sku: 'sku' },
        rows: [],
      }).success,
    ).toBe(false)
  })

  it('validates confirm body', () => {
    expect(
      confirmImportBodySchema.safeParse({ workspace_slug: SLUG, expected_version: 1 }).success,
    ).toBe(true)
    expect(
      confirmImportBodySchema.safeParse({ workspace_slug: SLUG, expected_version: 0 }).success,
    ).toBe(false)
  })
})

describe('import-sync api client', () => {
  it('posts preview with idempotency key', async () => {
    bffRequestMock.mockResolvedValue(PREVIEW)
    const result = await previewImport(
      {
        workspace_slug: SLUG,
        source_name: 'catalog.csv',
        mapping: { sku: 'sku', name: 'name', price: 'price' },
        rows: [{ sku: 'SKU-1' }],
      },
      KEY,
    )
    expect(result.status).toBe('validated')
    const call = bffRequestMock.mock.calls[0] ?? []
    expect(call[0]).toBe('/bff/import-sync/requests')
    expect((call[1] as { headers: Record<string, string> }).headers['Idempotency-Key']).toBe(KEY)
  })

  it('reads persisted preview and detail with encoded slug', async () => {
    bffRequestMock.mockResolvedValue(PREVIEW)
    await getImportPreview(SLUG, IMPORT_ID)
    await getImportDetail(SLUG, IMPORT_ID)
    expect(bffRequestMock.mock.calls[0]?.[0]).toBe(
      `/bff/import-sync/requests/${IMPORT_ID}?workspace_slug=${SLUG}`,
    )
    expect(bffRequestMock.mock.calls[1]?.[0]).toBe(`/bff/imports/${IMPORT_ID}?workspace_slug=${SLUG}`)
  })

  it('lists imports and confirms via path id', async () => {
    bffRequestMock.mockResolvedValueOnce({ items: [], total: 0 })
    await listImports(SLUG)
    expect(bffRequestMock.mock.calls[0]?.[0]).toBe(`/bff/import-sync?workspace_slug=${SLUG}`)

    bffRequestMock.mockResolvedValueOnce({ ...PREVIEW, status: 'confirmed', applied: 1, failed: 1 })
    const confirmed = await confirmImport(SLUG, IMPORT_ID, { expected_version: 1 }, KEY)
    expect(confirmed.status).toBe('confirmed')
    const call = bffRequestMock.mock.calls[1] ?? []
    expect(call[0]).toBe(`/bff/imports/${IMPORT_ID}/confirm`)
    expect(call[1]?.body).toMatchObject({ workspace_slug: SLUG, expected_version: 1 })
  })

  it('rejects invalid import ids before calling the bff', async () => {
    await expect(getImportPreview(SLUG, 'nope')).rejects.toThrow()
    await expect(confirmImport(SLUG, 'nope', { expected_version: 1 }, KEY)).rejects.toThrow()
    expect(bffRequestMock).not.toHaveBeenCalled()
  })
})

describe('import-sync formatters', () => {
  it('keeps quoted commas and refuses ambiguous columns or truncated prices', () => {
    expect(parseCsv('sku,name,price\nA,"Kopi, Susu","15,000"').rows).toEqual([
      { sku: 'A', name: 'Kopi, Susu', price: '15,000' },
    ])
    expect(() => parseCsv('sku,name,price\nA,Kopi,15,000')).toThrow()
    expect(() => parseCsv('sku,name,Name\nA,B,C')).toThrow()
    expect(() => parseCsv('sku,name\nA,"Kopi')).toThrow()
  })

  it('parses csv into columns and rows', () => {
    const parsed = parseCsv('sku,name,price\nSKU-1,Coffee,15000\nSKU-2,Tea, 12000')
    expect(parsed.columns).toEqual(['sku', 'name', 'price'])
    expect(parsed.rows).toEqual([
      { sku: 'SKU-1', name: 'Coffee', price: '15000' },
      { sku: 'SKU-2', name: 'Tea', price: '12000' },
    ])
    expect(parseCsv('')).toEqual({ columns: [], rows: [] })
    expect(parseCsv('sku,name')).toEqual({ columns: ['sku', 'name'], rows: [] })
  })

  it('builds a default mapping from header names', () => {
    expect(defaultMapping(['SKU', 'Nama', 'Harga'])).toEqual({
      sku: 'SKU',
      name: 'Nama',
      price: 'Harga',
    })
    expect(defaultMapping(['kode', 'name'])).toEqual({ sku: 'kode', name: 'name' })
    expect(defaultMapping(['foo'])).toEqual({})
  })

  it('labels states, errors and summaries in Indonesian', () => {
    expect(formatImportState('validated')).toBe('Tervalidasi')
    expect(formatImportState('confirmed')).toBe('Diterapkan sebagian')
    expect(formatImportState('uploaded')).toBe('Terunggah')
    expect(formatRowError('duplicate_sku_in_file')).toBe('SKU duplikat di dalam berkas')
    expect(formatRowError('missing_sku_column')).toBe('Kolom SKU hilang')
    expect(summarizeRows(PREVIEW.rows)).toEqual({ valid: 1, conflicts: 1 })
    expect(previewSummary(PREVIEW)).toContain('1 baris valid')
    expect(previewSummary(PREVIEW)).toContain('1 konflik')
    expect(
      previewSummary({ ...PREVIEW, status: 'confirmed', summary: { total: 2, applied: 1, failed: 1 } }),
    ).toContain('1 baris diterapkan')
    expect(
      previewSummary({ ...PREVIEW, status: 'uploaded', reason: 'missing_sku_column' }),
    ).toContain('Kolom SKU hilang')
  })
})
