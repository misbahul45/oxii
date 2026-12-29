import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const BACKEND_TOKEN = 'backend-session-token-abcdef0123456789'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const SESSION_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'
const OTHER_SESSION_ID = '7c9b1e04-2a5d-4f38-9e7a-1d2c3b4a5f60'

const cookiesMock = vi.hoisted(() => vi.fn())

vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))

import { GET as sessionsRoute } from '@/app/bff/auth/sessions/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

function getRequest(): Request {
  return new Request('http://localhost:3000/bff/auth/sessions', { method: 'GET' })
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
    method: init?.method,
    authorization: headers.get('authorization'),
  }
}

async function authenticatedStore(options: { withCookie?: boolean } = {}) {
  const withCookie = options.withCookie ?? true
  const token = await signSessionToken(
    createSessionPayload({
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'demo@oxii.local', role: 'owner' },
      backendToken: BACKEND_TOKEN,
      ttlSeconds: 3600,
    }),
  )
  cookiesMock.mockResolvedValue({
    get: (name: string) =>
      withCookie && name === 'oxii_session' ? { name, value: token } : undefined,
    set: vi.fn(),
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
  cookiesMock.mockReset()
})

describe('session list proxy', () => {
  it('forwards the bearer token and returns only session metadata', async () => {
    await authenticatedStore()
    const fetchMock = upstreamResponse(200, {
      data: {
        sessions: [
          {
            id: SESSION_ID,
            created_at: '2026-01-02T03:04:05Z',
            expires_at: '2026-01-02T11:04:05Z',
            current: true,
          },
          {
            id: OTHER_SESSION_ID,
            created_at: '2026-01-01T03:04:05+00:00',
            expires_at: '2026-01-01T11:04:05+00:00',
            current: false,
          },
        ],
      },
    })

    const response = await sessionsRoute(getRequest())

    expect(response.status).toBe(200)
    expect(response.headers.get('cache-control')).toContain('no-store')
    const payload = await response.json()
    expect(payload.data.sessions).toEqual([
      {
        id: SESSION_ID,
        created_at: '2026-01-02T03:04:05Z',
        expires_at: '2026-01-02T11:04:05Z',
        current: true,
      },
      {
        id: OTHER_SESSION_ID,
        created_at: '2026-01-01T03:04:05+00:00',
        expires_at: '2026-01-01T11:04:05+00:00',
        current: false,
      },
    ])
    expect(JSON.stringify(payload)).not.toContain(BACKEND_TOKEN)
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/sessions',
      method: 'GET',
      authorization: `Bearer ${BACKEND_TOKEN}`,
    })
  })

  it('requires an authenticated session', async () => {
    await authenticatedStore({ withCookie: false })

    const response = await sessionsRoute(getRequest())

    expect(response.status).toBe(401)
    expect((await response.json()).error.code).toBe('UNAUTHENTICATED')
  })

  it('rejects a backend response that leaks extra fields', async () => {
    await authenticatedStore()
    upstreamResponse(200, {
      data: {
        sessions: [
          {
            id: SESSION_ID,
            created_at: '2026-01-02T03:04:05Z',
            expires_at: '2026-01-02T11:04:05Z',
            current: true,
            token: BACKEND_TOKEN,
          },
        ],
      },
    })

    const response = await sessionsRoute(getRequest())

    expect(response.status).toBe(502)
    expect((await response.json()).error.code).toBe('UPSTREAM_INVALID_RESPONSE')
  })

  it('maps a rejected backend session to 401', async () => {
    await authenticatedStore()
    upstreamResponse(401, { error: { code: 'UNAUTHORIZED', message: 'Authentication required' } })

    const response = await sessionsRoute(getRequest())

    expect(response.status).toBe(401)
    expect((await response.json()).error.code).toBe('UNAUTHORIZED')
  })
})
