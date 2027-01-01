import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { session, backend } = vi.hoisted(() => ({
  session: vi.fn(),
  backend: vi.fn(),
}))

vi.mock('server-only', () => ({}))
vi.mock('@/lib/auth/session', () => ({ getSession: session }))
vi.mock('@/lib/env', () => ({
  getServerConfig: () => ({
    apiUrl: 'http://127.0.0.1:8000',
    internalApiSecret: 'internal-secret',
    sessionSecret: 'test-secret',
    sessionTtlSeconds: 3600,
    timeoutMs: 8000,
    isProductionLike: false,
    appEnv: 'test',
    appVersion: 'test',
  }),
}))
vi.mock('@/lib/api/backend', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api/backend')>()),
  backendFetch: backend,
}))

import { GET as listImports } from './route'
import { POST as previewRequest } from './requests/route'
import { GET as previewRead } from './requests/[importId]/route'
import { GET as importDetail } from '../imports/[importId]/route'
import { POST as confirmImport } from '../imports/[importId]/confirm/route'

const ORIGIN = 'http://localhost:3000'
const IMPORT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'

function get(path: string) {
  return new Request(`${ORIGIN}${path}`, { method: 'GET', headers: { origin: ORIGIN } })
}

function post(path: string, body: unknown, key: string | null = IDEMPOTENCY_KEY) {
  const headers: Record<string, string> = { origin: ORIGIN, 'content-type': 'application/json' }
  if (key) headers['idempotency-key'] = key
  return new Request(`${ORIGIN}${path}`, { method: 'POST', headers, body: JSON.stringify(body) })
}

function idContext(value: string) {
  return { params: Promise.resolve({ importId: value }) }
}

const PREVIEW_BODY = {
  workspace_slug: 'toko-maju',
  source_name: 'catalog.csv',
  mapping: { sku: 'sku', name: 'name', price: 'price' },
  rows: [{ sku: 'SKU-1', name: 'Coffee', price: '15000' }],
}

beforeEach(() => {
  session.mockResolvedValue({ token: 'session-token' })
  backend.mockResolvedValue({ data: { items: [], total: 0 }, status: 200, requestId: 'req-1' })
})

afterEach(() => {
  session.mockReset()
  backend.mockReset()
})

describe('bff import-sync routes', () => {
  it('rejects unauthenticated requests', async () => {
    session.mockResolvedValue(null)
    const response = await listImports(get('/bff/import-sync?workspace_slug=toko-maju'))
    expect(response.status).toBe(401)
  })

  it('forwards list and preview reads', async () => {
    const list = await listImports(get('/bff/import-sync?workspace_slug=toko-maju'))
    expect(list.status).toBe(200)
    expect(backend.mock.calls[0]?.[0]).toBe('/api/v1/import-sync?workspace_slug=toko-maju')

    const preview = await previewRead(
      get(`/bff/import-sync/requests/${IMPORT_ID}?workspace_slug=toko-maju`),
      idContext(IMPORT_ID),
    )
    expect(preview.status).toBe(200)
    expect(backend.mock.calls[1]?.[0]).toBe(
      `/api/v1/import-sync/requests/${IMPORT_ID}?workspace_slug=toko-maju`,
    )

    const detail = await importDetail(
      get(`/bff/imports/${IMPORT_ID}?workspace_slug=toko-maju`),
      idContext(IMPORT_ID),
    )
    expect(detail.status).toBe(200)
    expect(backend.mock.calls[2]?.[0]).toBe(`/api/v1/imports/${IMPORT_ID}?workspace_slug=toko-maju`)
  })

  it('rejects invalid import id', async () => {
    const response = await importDetail(get('/bff/imports/nope?workspace_slug=toko-maju'), idContext('nope'))
    expect(response.status).toBe(400)
  })

  it('forwards preview mutation with idempotency key', async () => {
    const response = await previewRequest(post('/bff/import-sync/requests', PREVIEW_BODY))
    expect(response.status).toBe(200)
    const [path, options] = backend.mock.calls[0] ?? []
    expect(path).toBe('/api/v1/import-sync/requests')
    expect(options?.method).toBe('POST')
    expect((options as { headers: Record<string, string> }).headers['Idempotency-Key']).toBe(IDEMPOTENCY_KEY)
    expect(options?.body).toMatchObject({ workspace_slug: 'toko-maju' })
  })

  it('rejects preview without idempotency key or valid body', async () => {
    const noKey = await previewRequest(post('/bff/import-sync/requests', PREVIEW_BODY, null))
    expect(noKey.status).toBe(400)
    const badBody = await previewRequest(
      post('/bff/import-sync/requests', { workspace_slug: 'toko-maju', mapping: {}, rows: [] }),
    )
    expect(badBody.status).toBe(400)
  })

  it('forwards confirm mutation to the backend path id', async () => {
    const response = await confirmImport(
      post(`/bff/imports/${IMPORT_ID}/confirm`, {
        workspace_slug: 'toko-maju',
        expected_version: 1,
      }),
      idContext(IMPORT_ID),
    )
    expect(response.status).toBe(200)
    const [path, options] = backend.mock.calls[0] ?? []
    expect(path).toBe(`/api/v1/imports/${IMPORT_ID}/confirm`)
    expect((options as { headers: Record<string, string> }).headers['Idempotency-Key']).toBe(IDEMPOTENCY_KEY)
  })
})
