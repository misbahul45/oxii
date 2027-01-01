import { beforeEach, expect, it, vi } from 'vitest'
const { session, backend } = vi.hoisted(() => ({ session: vi.fn(), backend: vi.fn() }))
vi.mock('server-only', () => ({}))
vi.mock('@/lib/auth/session', () => ({ getSession: session }))
vi.mock('@/lib/api/backend', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api/backend')>()),
  backendFetch: backend,
}))
import { GET, POST } from './route'
const url = 'http://localhost:3000/bff/operations'
const key = '6f1a4c62-9d4e-4c55-9a70-53cb3dbe5fe2'
const request = (body: unknown, origin = 'http://localhost:3000') =>
  new Request(url, {
    method: 'POST',
    headers: { origin, 'content-type': 'application/json', 'Idempotency-Key': key },
    body: JSON.stringify(body),
  })
beforeEach(() => {
  vi.clearAllMocks()
  session.mockResolvedValue({ token: 'session' })
  backend.mockResolvedValue({ data: { products: [] }, status: 200 })
})
it('only reads an authenticated business view', async () => {
  const read = () => GET(new Request(url + '?area=commerce&workspace_slug=shop'))
  session.mockResolvedValueOnce(null)
  expect((await read()).status).toBe(401)
  expect((await read()).status).toBe(200)
  expect(backend).toHaveBeenCalledWith(
    '/api/v1/commerce?workspace_slug=shop',
    expect.objectContaining({ backendToken: 'session' }),
  )
})
it('rejects arbitrary paths, unknown actions, ownership overrides and cross-origin writes', async () => {
  const body = {
    operation: 'PRD-001',
    values: { workspace_slug: 'shop', sku: 'OX1', name: 'Kopi' },
  }
  for (const invalid of [
    { ...body, operation: 'admin' },
    { ...body, values: { ...body.values, unexpected: true } },
    { operation: 'SET-SUPPLIER', values: { workspace_slug: 'shop', branches: [] } },
    {
      operation: 'SET-LOCATION',
      values: { workspace_slug: 'shop', branches: [{ name: 'HQ', code: 'HQ', owner_id: key }] },
    },
    {
      operation: 'SAL-001',
      values: { workspace_slug: 'shop', items: [{ product_id: key, quantity: 1, unit_price: 1 }] },
    },
    { ...body, target: '../admin' },
    { ...body, values: { ...body.values, tenant_id: key } },
  ]) {
    expect((await POST(request(invalid))).status).toBeGreaterThanOrEqual(400)
  }
  expect((await POST(request(body, 'https://unrelated.invalid'))).status).toBe(403)
  expect(backend).not.toHaveBeenCalled()
})
it('rejects malformed upstream responses', async () => {
  backend.mockResolvedValueOnce({ status: 200, data: null })
  expect((await GET(new Request(url + '?area=commerce&workspace_slug=shop'))).status).toBe(502)
})
