import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

import { POST as confirmPasswordReset } from '@/app/bff/auth/password/reset/confirm/route'
import { POST as requestPasswordReset } from '@/app/bff/auth/password/reset/route'
import { POST as verifyEmail } from '@/app/bff/auth/email/verify/route'
import { POST as register } from '@/app/bff/auth/register/route'

const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const PASSWORD = 'sandi-panjang-123'
const EMAIL = 'demo@oxii.local'
const TOKEN = 'v1.9f8c1b7e5d3a4c2b8a6f0e1d2c3b4a59'

function postRequest(path: string, body: unknown, headers: Record<string, string> = {}): Request {
  return new Request(`http://localhost:3000${path}`, {
    method: 'POST',
    headers: {
      origin: 'http://localhost:3000',
      'content-type': 'application/json',
      'idempotency-key': IDEMPOTENCY_KEY,
      ...headers,
    },
    body: JSON.stringify(body),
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
    method: init?.method,
    body: typeof init?.body === 'string' ? JSON.parse(init.body) : init?.body,
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('registration proxy', () => {
  it('forwards the idempotency key and keeps the account pending verification', async () => {
    const fetchMock = upstreamResponse(202, { data: { status: 'pending_verification' } })

    const response = await register(
      postRequest('/bff/auth/register', { email: EMAIL, password: PASSWORD }),
    )

    expect(response.status).toBe(202)
    const payload = await response.json()
    expect(payload.data.status).toBe('pending_verification')
    expect(JSON.stringify(payload)).not.toContain(PASSWORD)
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/authentication/requests',
      method: 'POST',
      idempotencyKey: IDEMPOTENCY_KEY,
      body: { email: EMAIL, password: PASSWORD },
    })
  })

  it('answers a duplicate email exactly like a new one', async () => {
    upstreamResponse(202, { data: { status: 'pending_verification' } })
    const first = await register(
      postRequest('/bff/auth/register', { email: EMAIL, password: PASSWORD }),
    )
    const firstBody = await first.json()

    upstreamResponse(202, { data: { status: 'pending_verification' } })
    const duplicate = await register(
      postRequest('/bff/auth/register', { email: EMAIL, password: PASSWORD }),
    )

    expect(duplicate.status).toBe(first.status)
    expect({ ...(await duplicate.json()), request_id: null }).toEqual({
      ...firstBody,
      request_id: null,
    })
  })

  it('rejects a short password before touching the backend', async () => {
    const fetchMock = upstreamResponse(202, { data: { status: 'pending_verification' } })

    const response = await register(
      postRequest('/bff/auth/register', { email: EMAIL, password: 'pendek' }),
    )

    expect(response.status).toBe(400)
    expect((await response.json()).error.code).toBe('VALIDATION_ERROR')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('refuses a request without a valid Idempotency-Key', async () => {
    const fetchMock = upstreamResponse(202, { data: { status: 'pending_verification' } })

    const response = await register(
      postRequest(
        '/bff/auth/register',
        { email: EMAIL, password: PASSWORD },
        {
          'idempotency-key': 'not-a-uuid',
        },
      ),
    )

    expect(response.status).toBe(400)
    expect((await response.json()).error.code).toBe('IDEMPOTENCY_KEY_REQUIRED')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('refuses a cross-site request', async () => {
    const fetchMock = upstreamResponse(202, { data: { status: 'pending_verification' } })

    const response = await register(
      postRequest(
        '/bff/auth/register',
        { email: EMAIL, password: PASSWORD },
        {
          origin: 'https://evil.test',
        },
      ),
    )

    expect(response.status).toBe(403)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('passes an upstream conflict through unchanged', async () => {
    upstreamResponse(409, { error: { code: 'VERSION_CONFLICT', message: 'Konflik versi' } })

    const response = await register(
      postRequest('/bff/auth/register', { email: EMAIL, password: PASSWORD }),
    )

    expect(response.status).toBe(409)
    expect((await response.json()).error.code).toBe('VERSION_CONFLICT')
  })

  it('refuses to report success when the upstream status is not pending', async () => {
    upstreamResponse(202, { data: { status: 'active' } })

    const response = await register(
      postRequest('/bff/auth/register', { email: EMAIL, password: PASSWORD }),
    )

    expect(response.status).toBe(502)
    expect((await response.json()).error.code).toBe('UPSTREAM_INVALID_RESPONSE')
  })
})

describe('email verification proxy', () => {
  it('confirms a token once and forwards only the token', async () => {
    const fetchMock = upstreamResponse(200, { data: { status: 'active' } })

    const response = await verifyEmail(postRequest('/bff/auth/email/verify', { token: TOKEN }))

    expect(response.status).toBe(200)
    expect(await response.json()).toMatchObject({ data: { status: 'active' } })
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/email/verify',
      method: 'POST',
      idempotencyKey: IDEMPOTENCY_KEY,
      body: { token: TOKEN },
    })
  })

  it('rejects a token that is too short to be real', async () => {
    const fetchMock = upstreamResponse(200, { data: { status: 'active' } })

    const response = await verifyEmail(postRequest('/bff/auth/email/verify', { token: 'abc' }))

    expect(response.status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('refuses to report success when the account is not active', async () => {
    upstreamResponse(200, { data: { status: 'pending_verification' } })

    const response = await verifyEmail(postRequest('/bff/auth/email/verify', { token: TOKEN }))

    expect(response.status).toBe(502)
    expect((await response.json()).error.code).toBe('UPSTREAM_INVALID_RESPONSE')
  })

  it('reports an expired or spent token as a rejected request', async () => {
    upstreamResponse(410, { error: { code: 'TOKEN_EXPIRED', message: 'Token kedaluwarsa' } })

    const response = await verifyEmail(postRequest('/bff/auth/email/verify', { token: TOKEN }))

    expect(response.status).toBe(410)
    expect(await response.json()).toMatchObject({ error: { code: 'TOKEN_EXPIRED' } })
  })
})

describe('password reset request proxy', () => {
  it('returns one generic answer whether or not the address is registered', async () => {
    upstreamResponse(202, { data: { status: 'reset_requested' } })
    const registered = await requestPasswordReset(
      postRequest('/bff/auth/password/reset', { email: EMAIL }),
    )
    const registeredBody = await registered.json()

    upstreamResponse(202, { data: { status: 'reset_requested' } })
    const unknown = await requestPasswordReset(
      postRequest('/bff/auth/password/reset', { email: 'nobody@oxii.local' }),
    )

    expect(registered.status).toBe(202)
    expect(registeredBody.data.status).toBe('reset_requested')
    expect({ ...(await unknown.json()), request_id: null }).toEqual({
      ...registeredBody,
      request_id: null,
    })
  })

  it('forwards the email and the idempotency key', async () => {
    const fetchMock = upstreamResponse(202, { data: { status: 'reset_requested' } })

    await requestPasswordReset(postRequest('/bff/auth/password/reset', { email: ` ${EMAIL} ` }))

    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/password/reset',
      method: 'POST',
      idempotencyKey: IDEMPOTENCY_KEY,
      body: { email: EMAIL },
    })
  })
})

describe('password reset request rejection', () => {
  it('refuses to report a request the upstream did not acknowledge', async () => {
    upstreamResponse(202, { data: { status: 'accepted' } })

    const response = await requestPasswordReset(
      postRequest('/bff/auth/password/reset', { email: EMAIL }),
    )

    expect(response.status).toBe(502)
    expect((await response.json()).error.code).toBe('UPSTREAM_INVALID_RESPONSE')
  })
})

describe('password reset confirmation proxy', () => {
  it('forwards the token and the new password only', async () => {
    const fetchMock = upstreamResponse(200, { data: { status: 'password_reset' } })

    const response = await confirmPasswordReset(
      postRequest('/bff/auth/password/reset/confirm', { token: TOKEN, password: PASSWORD }),
    )

    expect(response.status).toBe(200)
    const payload = await response.json()
    expect(payload.data.status).toBe('password_reset')
    expect(JSON.stringify(payload)).not.toContain(PASSWORD)
    expect(upstreamCall(fetchMock)).toMatchObject({
      path: '/api/v1/auth/password/reset/confirm',
      method: 'POST',
      idempotencyKey: IDEMPOTENCY_KEY,
      body: { token: TOKEN, password: PASSWORD },
    })
  })

  it('applies the same password length rule as registration', async () => {
    const fetchMock = upstreamResponse(200, { data: { status: 'password_reset' } })

    const response = await confirmPasswordReset(
      postRequest('/bff/auth/password/reset/confirm', { token: TOKEN, password: 'a'.repeat(11) }),
    )

    expect(response.status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()
  })
})
