import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const BACKEND_TOKEN = 'backend-session-token-abcdef0123456789'
const SESSION_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'

const cookiesMock = vi.hoisted(() => vi.fn())

vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))

import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'
import { POST as deactivateRoute } from '@/app/bff/auth/account/deactivate/route'
import { POST as revokeRoute } from '@/app/bff/auth/sessions/revoke/route'

async function signedSessionCookie(): Promise<string> {
  return signSessionToken(
    createSessionPayload({
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'demo@oxii.local', role: 'member' },
      backendToken: BACKEND_TOKEN,
      ttlSeconds: 3600,
    }),
  )
}

function postRequest(path: string, body?: string, headers: Record<string, string> = {}): Request {
  return new Request(`http://localhost:3000${path}`, {
    method: 'POST',
    headers: {
      origin: 'http://localhost:3000',
      'idempotency-key': IDEMPOTENCY_KEY,
      ...(body === undefined ? {} : { 'content-type': 'application/json' }),
      ...headers,
    },
    body,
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
    idempotencyKey: headers.get('idempotency-key'),
    authorization: headers.get('authorization'),
    method: init?.method,
    body: typeof init?.body === 'string' ? JSON.parse(init.body) : init?.body,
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

describe('account deactivation proxy', () => {
  it('forwards the idempotency key and bearer token without a request body', async () => {
    const { set } = await authenticatedStore()
    const fetchMock = upstreamResponse(200, {
      data: { status: 'deactivated', retention_days: 30 },
    })

    const response = await deactivateRoute(postRequest('/bff/auth/account/deactivate'))

    expect(response.status).toBe(200)
    const payload = await response.json()
    expect(payload.data).toEqual({ status: 'deactivated', retention_days: 30 })
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/account/deactivate',
      method: 'POST',
      idempotencyKey: IDEMPOTENCY_KEY,
      authorization: `Bearer ${BACKEND_TOKEN}`,
      body: undefined,
    })
    expect(set).toHaveBeenCalled()
  })

  it('clears the session cookie on success and never exposes the backend token', async () => {
    const { set } = await authenticatedStore()
    upstreamResponse(200, { data: { status: 'deactivated', retention_days: 30 } })

    const response = await deactivateRoute(postRequest('/bff/auth/account/deactivate'))
    const payload = await response.json()

    expect(set).toHaveBeenCalledWith('oxii_session', '', expect.objectContaining({ maxAge: 0 }))
    expect(JSON.stringify(payload)).not.toContain(BACKEND_TOKEN)
  })

  it('returns the sole owner conflict as a 409', async () => {
    await authenticatedStore()
    upstreamResponse(409, {
      error: {
        code: 'ACCOUNT_OWNERSHIP_CONFLICT',
        message: 'Transfer workspace ownership before deactivating',
      },
    })

    const response = await deactivateRoute(postRequest('/bff/auth/account/deactivate'))
    const payload = await response.json()

    expect(response.status).toBe(409)
    expect(payload.error.code).toBe('ACCOUNT_OWNERSHIP_CONFLICT')
  })

  it('rejects a request body before touching the backend', async () => {
    await authenticatedStore()
    const fetchMock = upstreamResponse(200, {
      data: { status: 'deactivated', retention_days: 30 },
    })

    const response = await deactivateRoute(
      postRequest('/bff/auth/account/deactivate', JSON.stringify({ confirm: true })),
    )

    expect(response.status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects a cross-site request', async () => {
    await authenticatedStore()

    const response = await deactivateRoute(
      postRequest('/bff/auth/account/deactivate', undefined, {
        origin: 'https://evil.example',
      }),
    )

    expect(response.status).toBe(403)
    expect((await response.json()).error.code).toBe('CSRF_REJECTED')
  })

  it('requires an idempotency key', async () => {
    await authenticatedStore()

    const response = await deactivateRoute(
      postRequest('/bff/auth/account/deactivate', undefined, { 'idempotency-key': '' }),
    )

    expect(response.status).toBe(400)
    expect((await response.json()).error.code).toBe('IDEMPOTENCY_KEY_REQUIRED')
  })

  it('requires an authenticated session', async () => {
    await authenticatedStore({ withCookie: false })

    const response = await deactivateRoute(postRequest('/bff/auth/account/deactivate'))

    expect(response.status).toBe(401)
    expect((await response.json()).error.code).toBe('UNAUTHENTICATED')
  })
})

describe('session revoke proxy', () => {
  it('forwards the session id with the idempotency key and bearer token', async () => {
    await authenticatedStore()
    const fetchMock = upstreamResponse(200, {
      data: { session_id: SESSION_ID, revoked: true },
    })

    const response = await revokeRoute(
      postRequest('/bff/auth/sessions/revoke', JSON.stringify({ session_id: SESSION_ID })),
    )

    expect(response.status).toBe(200)
    const payload = await response.json()
    expect(payload.data).toEqual({ session_id: SESSION_ID, revoked: true })
    expect(JSON.stringify(payload)).not.toContain(BACKEND_TOKEN)
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/sessions/revoke',
      method: 'POST',
      idempotencyKey: IDEMPOTENCY_KEY,
      authorization: `Bearer ${BACKEND_TOKEN}`,
      body: { session_id: SESSION_ID },
    })
  })

  it('rejects a body without a valid session id', async () => {
    await authenticatedStore()
    const fetchMock = upstreamResponse(200, {
      data: { session_id: SESSION_ID, revoked: true },
    })

    const missing = await revokeRoute(postRequest('/bff/auth/sessions/revoke', JSON.stringify({})))
    const invalid = await revokeRoute(
      postRequest('/bff/auth/sessions/revoke', JSON.stringify({ session_id: 'abc' })),
    )

    expect(missing.status).toBe(400)
    expect(invalid.status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects a cross-site request and requires an idempotency key', async () => {
    await authenticatedStore()

    const crossSite = await revokeRoute(
      postRequest('/bff/auth/sessions/revoke', JSON.stringify({ session_id: SESSION_ID }), {
        origin: 'https://evil.example',
      }),
    )
    const noKey = await revokeRoute(
      postRequest('/bff/auth/sessions/revoke', JSON.stringify({ session_id: SESSION_ID }), {
        'idempotency-key': '',
      }),
    )

    expect(crossSite.status).toBe(403)
    expect(noKey.status).toBe(400)
  })

  it('requires an authenticated session', async () => {
    await authenticatedStore({ withCookie: false })

    const response = await revokeRoute(
      postRequest('/bff/auth/sessions/revoke', JSON.stringify({ session_id: SESSION_ID })),
    )

    expect(response.status).toBe(401)
    expect((await response.json()).error.code).toBe('UNAUTHENTICATED')
  })
})
