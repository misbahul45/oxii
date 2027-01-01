import { beforeEach, expect, it, vi } from 'vitest'
const { session, backend } = vi.hoisted(() => ({ session: vi.fn(), backend: vi.fn() }))
vi.mock('server-only', () => ({}))
vi.mock('@/lib/auth/session', () => ({ getSession: session }))
vi.mock('@/lib/api/backend', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api/backend')>()),
  backendFetch: backend,
}))
import { GET, POST } from './route'
const url = 'http://localhost:3000/bff/multimodal?workspace_slug=warung'
const key = '6f1a4c62-9d4e-4c55-9a70-53cb3dbe5fe2'

beforeEach(() => {
  vi.resetAllMocks()
  session.mockResolvedValue({ token: 'server-token' })
})

it('rejects foreign origins before accessing a session or reading an upload', async () => {
  const result = await POST(
    new Request(url, {
      method: 'POST',
      headers: { origin: 'https://other.invalid', 'Idempotency-Key': key },
      body: new FormData(),
    }),
  )
  expect(result.status).toBe(403)
  expect(session).not.toHaveBeenCalled()
  expect(backend).not.toHaveBeenCalled()
})

it('does not expose extra fields from receipt history', async () => {
  backend.mockResolvedValue({ data: { receipts: [], private_image: 'sensitive' } })
  const result = await GET(new Request(url))
  expect(result.status).toBe(502)
  expect(await result.text()).not.toContain('sensitive')
})

it('rejects client-supplied ownership on corrections', async () => {
  const result = await POST(
    new Request(url, {
      method: 'POST',
      headers: {
        origin: 'http://localhost:3000',
        'Content-Type': 'application/json',
        'Idempotency-Key': key,
      },
      body: JSON.stringify({
        document_id: key,
        merchant: 'Toko',
        total: 9000,
        expected_version: 1,
        workspace_slug: 'warung',
        owner_id: key,
      }),
    }),
  )
  expect(result.status).toBe(400)
  expect(backend).not.toHaveBeenCalled()
})
