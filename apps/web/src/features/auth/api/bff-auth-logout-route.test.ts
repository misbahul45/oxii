import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const BACKEND_TOKEN = 'backend-session-token-abcdef0123456789'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'

const cookiesMock = vi.hoisted(() => vi.fn())

vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))

import { POST as logoutRoute } from '@/app/bff/auth/logout/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

async function signedSessionCookie(): Promise<string> {
  return signSessionToken(
    createSessionPayload({
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'demo@oxii.local', role: 'member' },
      backendToken: BACKEND_TOKEN,
      ttlSeconds: 3600,
    }),
  )
}

function postRequest(path: string, headers: Record<string, string> = {}): Request {
  return new Request(`http://localhost:3000${path}`, {
    method: 'POST',
    headers: {
      origin: 'http://localhost:3000',
      ...headers,
    },
  })
}

function upstreamResponse(status: number, payload?: unknown) {
  const fetchMock = vi.fn(
    async (_input: RequestInfo | URL, _init?: RequestInit) =>
      new Response(payload === undefined ? null : JSON.stringify(payload), {
        status,
        headers: { 'content-type': 'application/json' },
      }),
  )
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function upstreamCall(fetchMock: ReturnType<typeof upstreamResponse>) {
  const [url, init] = fetchMock.mock.calls[0] ?? []
  const headers = new Headers(init?.headers)
  return {
    path: new URL(String(url)).pathname,
    authorization: headers.get('authorization'),
    method: init?.method,
  }
}

async function authenticatedStore(options: { withCookie?: boolean } = {}) {
  const withCookie = options.withCookie ?? true
  const set = vi.fn()
  const value = withCookie ? await signedSessionCookie() : null
  cookiesMock.mockResolvedValue({
    get: (name: string) =>
      value !== null && name === 'oxii_session' ? { name, value } : undefined,
    set,
  })
  return { set }
}

afterEach(() => {
  vi.unstubAllGlobals()
  cookiesMock.mockReset()
})

describe('logout proxy', () => {
  it('revokes the backend session and clears the local cookie', async () => {
    const { set } = await authenticatedStore()
    const fetchMock = upstreamResponse(200, { data: { logged_out: true } })

    const response = await logoutRoute(postRequest('/bff/auth/logout'))

    expect(response.status).toBe(200)
    expect(await response.json()).toMatchObject({ data: { logged_out: true } })
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/logout',
      method: 'POST',
      authorization: `Bearer ${BACKEND_TOKEN}`,
    })
    expect(set).toHaveBeenCalledWith('oxii_session', '', expect.objectContaining({ maxAge: 0 }))
  })

  it('still clears the cookie and reports success when the backend is unreachable', async () => {
    const { set } = await authenticatedStore()
    const fetchMock = vi.fn(async () => {
      throw new Error('connection refused')
    })
    vi.stubGlobal('fetch', fetchMock)

    const response = await logoutRoute(postRequest('/bff/auth/logout'))

    expect(response.status).toBe(200)
    expect(await response.json()).toMatchObject({ data: { logged_out: true } })
    expect(set).toHaveBeenCalledWith('oxii_session', '', expect.objectContaining({ maxAge: 0 }))
  })

  it('clears the cookie without calling the backend when no session exists', async () => {
    const { set } = await authenticatedStore({ withCookie: false })
    const fetchMock = upstreamResponse(200, { data: { logged_out: true } })

    const response = await logoutRoute(postRequest('/bff/auth/logout'))

    expect(response.status).toBe(200)
    expect(fetchMock).not.toHaveBeenCalled()
    expect(set).toHaveBeenCalledWith('oxii_session', '', expect.objectContaining({ maxAge: 0 }))
  })

  it('rejects a cross-site request', async () => {
    await authenticatedStore()
    const fetchMock = upstreamResponse(200, { data: { logged_out: true } })

    const response = await logoutRoute(
      postRequest('/bff/auth/logout', { origin: 'https://evil.test' }),
    )

    expect(response.status).toBe(403)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('never exposes the backend token in the response', async () => {
    await authenticatedStore()
    upstreamResponse(200, { data: { logged_out: true } })

    const response = await logoutRoute(postRequest('/bff/auth/logout'))
    const payload = await response.json()

    expect(JSON.stringify(payload)).not.toContain(BACKEND_TOKEN)
  })
})
