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

import { GET as listConnections } from './route'
import { GET as listProviders } from './providers/route'
import { POST as connectRequest } from './requests/route'
import { GET as lookupRequest } from './requests/[requestId]/route'
import { GET as getConnection } from './[integrationId]/route'
import { POST as disconnect } from './[integrationId]/disconnect/route'

const ORIGIN = 'http://localhost:3000'
const INTEGRATION_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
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
  return { params: Promise.resolve({ integrationId: value, requestId: value, importId: value }) }
}

beforeEach(() => {
  session.mockResolvedValue({ token: 'session-token' })
  backend.mockResolvedValue({ data: { items: [], total: 0 }, status: 200, requestId: 'req-1' })
})

afterEach(() => {
  session.mockReset()
  backend.mockReset()
})

describe('bff integrations routes', () => {
  it('rejects unauthenticated requests', async () => {
    session.mockResolvedValue(null)
    const response = await listConnections(get('/bff/integrations?workspace_slug=toko-maju'))
    expect(response.status).toBe(401)
    const body = await response.json()
    expect(body.error.code).toBe('UNAUTHENTICATED')
  })

  it('rejects missing workspace slug', async () => {
    const response = await listConnections(get('/bff/integrations'))
    expect(response.status).toBe(400)
  })

  it('forwards list and providers reads to the backend', async () => {
    const list = await listConnections(get('/bff/integrations?workspace_slug=toko-maju'))
    expect(list.status).toBe(200)
    expect(backend.mock.calls[0]?.[0]).toBe('/api/v1/integrations?workspace_slug=toko-maju')

    const providers = await listProviders(get('/bff/integrations/providers'))
    expect(providers.status).toBe(200)
    expect(backend.mock.calls[1]?.[0]).toBe('/api/v1/integrations/providers')
  })

  it('forwards connect with idempotency key and correlation id', async () => {
    const response = await connectRequest(
      post('/bff/integrations/requests', {
        workspace_slug: 'toko-maju',
        provider: 'shopee_catalog',
        external_account_ref: 'shop-1',
        scopes: ['catalog:read'],
      }),
    )
    expect(response.status).toBe(200)
    const [path, options] = backend.mock.calls[0] ?? []
    expect(path).toBe('/api/v1/integrations/requests')
    expect(options?.method).toBe('POST')
    expect((options as { headers: Record<string, string> }).headers['Idempotency-Key']).toBe(IDEMPOTENCY_KEY)
    expect((options as { headers: Record<string, string> | undefined })?.headers?.['x-request-id']).toBeTruthy()
    expect(options?.backendToken).toBe('session-token')
  })

  it('requires an idempotency key for mutations', async () => {
    const response = await connectRequest(
      post(
        '/bff/integrations/requests',
        { workspace_slug: 'toko-maju', provider: 'shopee_catalog', external_account_ref: 's' },
        null,
      ),
    )
    expect(response.status).toBe(400)
    const body = await response.json()
    expect(body.error.code).toBe('IDEMPOTENCY_KEY_REQUIRED')
  })

  it('rejects invalid ids on path routes', async () => {
    const detail = await getConnection(get('/bff/integrations/not-a-uuid?workspace_slug=toko-maju'), idContext('not-a-uuid'))
    expect(detail.status).toBe(400)
    const lookup = await lookupRequest(
      get('/bff/integrations/requests/req-12345678?workspace_slug=toko-maju'),
      idContext('req-12345678'),
    )
    expect(lookup.status).toBe(200)
    expect(backend.mock.calls[0]?.[0]).toContain('/api/v1/integrations/requests/req-12345678')
    const badLookup = await lookupRequest(get('/bff/integrations/requests/bad!id?workspace_slug=toko-maju'), idContext('bad!id'))
    expect(badLookup.status).toBe(400)
  })

  it('forwards disconnect to the backend path id', async () => {
    const response = await disconnect(
      post(`/bff/integrations/${INTEGRATION_ID}/disconnect`, {
        workspace_slug: 'toko-maju',
        expected_version: 1,
      }),
      idContext(INTEGRATION_ID),
    )
    expect(response.status).toBe(200)
    const [path, options] = backend.mock.calls[0] ?? []
    expect(path).toBe(`/api/v1/integrations/${INTEGRATION_ID}/disconnect`)
    expect((options as { headers: Record<string, string> }).headers['Idempotency-Key']).toBe(IDEMPOTENCY_KEY)
  })
})
