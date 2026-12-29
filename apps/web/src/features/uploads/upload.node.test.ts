import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { GET, POST } from '@/app/bff/uploads/route'

const { session, me, upload, sign } = vi.hoisted(() => ({
  session: vi.fn(),
  me: vi.fn(),
  upload: vi.fn(),
  sign: vi.fn(),
}))
vi.mock('server-only', () => ({}))
vi.mock('@/lib/auth/session', () => ({ getSession: session }))
vi.mock('@/lib/api/backend', () => ({ backendFetch: me, BackendError: class extends Error {} }))
vi.mock('uploadthing/server', () => ({
  UTApi: class {
    uploadFiles = upload
    generateSignedURL = sign
  },
}))
const origin = 'http://localhost:3000'
function send(size = 3, source = origin, count = 1) {
  const body = new FormData()
  for (let i = 0; i < count; i++)
    body.append('file', new Blob([new Uint8Array(size)]), 'report.bin')
  return POST(
    new Request(origin + '/bff/uploads', { method: 'POST', headers: { origin: source }, body }),
  )
}
beforeEach(() => {
  vi.stubEnv('UPLOAD_ENCRYPTION_KEY', '')
  vi.stubEnv('UPLOADTHING_TOKEN', 'test-only')
  session.mockResolvedValue({ sub: 'user', tenant_id: 'tenant', token: 'backend' })
  me.mockResolvedValue({
    data: { id: 'user', tenant_id: 'tenant', email: 'a@example.com', role: 'owner' },
  })
  upload.mockResolvedValue({ data: { key: 'key' }, error: null })
  sign.mockResolvedValue({ ufsUrl: 'https://example.ufs.sh/f/key?signature=test' })
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
  vi.unstubAllEnvs()
  vi.clearAllMocks()
})
it('protects encrypted storage from disclosure, tampering, account switching and expiry', async () => {
  vi.stubEnv('UPLOAD_ENCRYPTION_KEY', 'a'.repeat(64))
  upload.mockResolvedValueOnce({ data: { key: 'key', ufsUrl: 'https://example.ufs.sh/f/key' } })
  const result = await send(64)
  expect(result.status).toBe(201)
  const { data } = await result.json()
  expect(data.url).toMatch(/^\/bff\/uploads\?ticket=/)
  const stored = upload.mock.calls[0]?.[0]
  if (!(stored instanceof File)) throw new Error('Expected a stored attachment')
  expect(stored.name).not.toContain('report')
  const bytes = new Uint8Array(await stored.arrayBuffer())
  expect(Buffer.from(bytes).includes(Buffer.alloc(64))).toBe(false)
  const download = () => GET(new Request(origin + data.url))
  const fetchMock = vi.fn(async () => new Response(bytes.slice()))
  vi.stubGlobal('fetch', fetchMock)
  session.mockResolvedValueOnce({ sub: 'other', tenant_id: 'tenant', token: 'second' })
  me.mockResolvedValueOnce({
    data: { id: 'other', tenant_id: 'tenant', email: 'b@example.com', role: 'owner' },
  })
  expect((await download()).status).toBe(403)
  expect(fetchMock).not.toHaveBeenCalled()
  const response = await download()
  expect(response.status).toBe(200)
  expect(new Uint8Array(await response.arrayBuffer())).toEqual(new Uint8Array(64))
  bytes[0] = (bytes[0] ?? 0) ^ 1
  expect((await download()).status).toBe(502)
  vi.useFakeTimers()
  vi.advanceTimersByTime(601000)
  expect((await download()).status).toBe(403)
})
it('requires same origin and an active matching tenant', async () => {
  expect((await send(1, 'https://other.example')).status).toBe(403)
  session.mockResolvedValueOnce(null)
  expect((await send()).status).toBe(401)
  me.mockResolvedValueOnce({
    data: { id: 'user', tenant_id: 'wrong', email: 'a@example.com', role: 'owner' },
  })
  expect((await send()).status).toBe(403)
  expect(upload).not.toHaveBeenCalled()
})
it('rejects empty, multiple and oversize files before storage', async () => {
  expect((await send(0)).status).toBe(400)
  expect((await send(1, origin, 2)).status).toBe(400)
  expect((await send(4194305)).status).toBe(413)
  expect((await send(4300000)).status).toBe(413)
  expect(upload).not.toHaveBeenCalled()
})
it('uploads a private attachment only after backend validation', async () => {
  const result = await send()
  expect(result.status).toBe(201)
  expect(me).toHaveBeenCalledWith('/api/v1/auth/me', { backendToken: 'backend' })
  expect(upload).toHaveBeenCalledWith(
    expect.objectContaining({ size: 3 }),
    expect.objectContaining({ acl: 'private', contentDisposition: 'attachment' }),
  )
  expect(await result.json()).toMatchObject({
    data: {
      key: 'key',
      size: 3,
      name: 'report.bin',
      url: 'https://example.ufs.sh/f/key?signature=test',
    },
  })
})
it('fails closed without configuration or on storage error', async () => {
  upload.mockRejectedValueOnce(new Error('sensitive detail'))
  const result = await send()
  expect(result.status).toBe(502)
  expect(await result.text()).not.toContain('sensitive detail')
  vi.stubEnv('UPLOADTHING_TOKEN', '')
  expect((await send()).status).toBe(503)
  expect(upload).toHaveBeenCalledTimes(1)
})
