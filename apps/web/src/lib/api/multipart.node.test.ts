import { afterEach, expect, it, vi } from 'vitest'
import { backendFetch } from './backend'
import { bffRequest } from './bff-client'

vi.mock('server-only', () => ({}))
vi.mock('@/lib/env', () => ({
  getServerConfig: () => ({ apiUrl: 'http://api.test', timeoutMs: 1000 }),
}))

afterEach(() => vi.unstubAllGlobals())

it.each(['browser', 'server'])('preserves multipart bytes and boundary on the %s', async (side) => {
  const form = new FormData()
  form.set('file', new Blob(['Panduan retur']), 'retur.txt')
  const send = vi.fn(async (_url: string, options: RequestInit) => {
    const request = new Request('http://example.test', options)
    expect(request.headers.get('content-type')).toMatch(/^multipart\/form-data; boundary=/)
    const file = (await request.formData()).get('file')
    if (!file || typeof file === 'string') throw new Error('Expected a file')
    expect(await file.text()).toBe('Panduan retur')
    return Response.json({ data: { version: 1 } })
  })
  vi.stubGlobal('fetch', send)
  const options = { method: 'POST' as const, body: form }
  if (side === 'server') await backendFetch('/api/v1/knowledge/uploads', options)
  else await bffRequest('/bff/knowledge/uploads', options)
  expect(send).toHaveBeenCalledOnce()
})
