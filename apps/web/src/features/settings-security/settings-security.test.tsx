import type { ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const cookiesMock = vi.hoisted(() => vi.fn())
const toastMock = vi.hoisted(() => ({
  success: vi.fn(),
  error: vi.fn(),
}))

vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))
vi.mock('next/navigation', () => ({
  usePathname: () => '/settings/privacy',
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), refresh: vi.fn() }),
}))
vi.mock('next-themes', () => ({
  useTheme: () => ({ theme: 'light', setTheme: vi.fn() }),
}))
vi.mock('@/features/auth/hooks/use-auth', () => ({
  useLogout: () => ({ mutate: vi.fn(), isPending: false }),
}))
vi.mock('sonner', () => ({ toast: toastMock }))

import { GET as listConsentsRoute } from '@/app/bff/settings-security/consents/route'
import { GET as enforcementRoute } from '@/app/bff/settings-security/consents/[purpose]/enforcement/route'
import { POST as grantConsentRoute } from '@/app/bff/settings-security/consents/[purpose]/grant/route'
import { GET as lookupRequestRoute } from '@/app/bff/settings-security/requests/[requestId]/route'
import { POST as revokeConsentRoute } from '@/app/bff/settings-security/requests/route'
import { POST as revokeAiConsentRoute } from '@/app/bff/settings/consent/revoke/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

import { AiConsentRevokePage } from './components/ai-consent-revoke-page'
import { PrivacySecurityPage } from './components/privacy-security-page'
import {
  PURPOSE_PARAM_PATTERN,
  REQUEST_ID_PARAM_PATTERN,
  grantConsentBodySchema,
  revokeAiConsentBodySchema,
  revokeConsentBodySchema,
  type ConsentEnforcement,
  type ConsentItem,
  type ConsentOverview,
} from './schemas/settings-security.schema'

const BACKEND_TOKEN = 'backend-secret-token-fg36-0123456789'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const CONSENT_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const REQUEST_ID = 'req-fg36-valid-12345678'

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

function makeItems(): ConsentItem[] {
  return [
    {
      tenant_id: TENANT_ID,
      consent_id: null,
      purpose: 'optional_analytics',
      label: 'Optional analytics',
      description: 'Aggregate workspace usage analytics.',
      consequence: 'Optional analytics collection stops immediately.',
      category: 'optional_processing',
      policy_version: '2026-01',
      decision: 'granted',
      version: 1,
      decided_at: null,
      withdrawn_at: null,
    },
    {
      tenant_id: TENANT_ID,
      consent_id: null,
      purpose: 'optional_product_telemetry',
      label: 'Product telemetry',
      description: 'Non-essential interaction telemetry.',
      consequence: 'Optional telemetry capture stops immediately.',
      category: 'optional_processing',
      policy_version: '2026-01',
      decision: 'granted',
      version: 1,
      decided_at: null,
      withdrawn_at: null,
    },
    {
      tenant_id: TENANT_ID,
      consent_id: null,
      purpose: 'optional_marketing_insights',
      label: 'Marketing insights',
      description: 'Optional campaign attribution insights.',
      consequence: 'Optional marketing profiling stops immediately.',
      category: 'optional_processing',
      policy_version: '2026-01',
      decision: 'granted',
      version: 1,
      decided_at: null,
      withdrawn_at: null,
    },
    {
      tenant_id: TENANT_ID,
      consent_id: null,
      purpose: 'optional_ai_processing',
      label: 'Optional AI processing',
      description: 'Optional AI-assisted drafting and summarization.',
      consequence: 'Subsequent optional AI processing requests are blocked.',
      category: 'optional_ai',
      policy_version: '2026-01',
      decision: 'granted',
      version: 1,
      decided_at: null,
      withdrawn_at: null,
    },
    {
      tenant_id: TENANT_ID,
      consent_id: null,
      purpose: 'optional_ai_training',
      label: 'Optional AI model improvement',
      description: 'Opt-in workspace patterns for AI improvement.',
      consequence: 'Workspace data is excluded from improvement runs.',
      category: 'optional_ai',
      policy_version: '2026-01',
      decision: 'granted',
      version: 1,
      decided_at: null,
      withdrawn_at: null,
    },
  ]
}

function makeOverview(overrides: Partial<ConsentOverview> = {}): ConsentOverview {
  return {
    tenant_id: TENANT_ID,
    actor_role: 'owner',
    can_manage_consent: true,
    policy_version: '2026-01',
    items: makeItems(),
    history: [],
    ...overrides,
  }
}

function makeEnforcement(overrides: Partial<ConsentEnforcement> = {}): ConsentEnforcement {
  return {
    tenant_id: TENANT_ID,
    purpose: 'optional_ai_processing',
    decision: 'granted',
    allowed: true,
    policy_version: '2026-01',
    version: 1,
    withdrawn_at: null,
    ...overrides,
  }
}

async function signedSessionCookie(): Promise<string> {
  return signSessionToken(
    createSessionPayload({
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'owner@oxii.local', role: 'owner' },
      backendToken: BACKEND_TOKEN,
      ttlSeconds: 3600,
    }),
  )
}

async function authenticatedStore(withCookie = true): Promise<void> {
  const value = withCookie ? await signedSessionCookie() : null
  cookiesMock.mockResolvedValue({
    get: (name: string) =>
      value !== null && name === 'oxii_session' ? { name, value } : undefined,
    set: vi.fn(),
  })
}

function postReq(path: string, body: unknown, headers: Record<string, string> = {}): Request {
  return new Request(`http://localhost:3000${path}`, {
    method: 'POST',
    headers: {
      origin: 'http://localhost:3000',
      'content-type': 'application/json',
      'idempotency-key': IDEMPOTENCY_KEY,
      'x-request-id': REQUEST_ID,
      ...headers,
    },
    body: JSON.stringify(body),
  })
}

function rawPostReq(path: string, rawBody: string, headers: Record<string, string> = {}): Request {
  return new Request(`http://localhost:3000${path}`, {
    method: 'POST',
    headers: {
      origin: 'http://localhost:3000',
      'content-type': 'application/json',
      'idempotency-key': IDEMPOTENCY_KEY,
      'x-request-id': REQUEST_ID,
      ...headers,
    },
    body: rawBody,
  })
}

function jsonRes(body: unknown, status = 200, requestId = REQUEST_ID): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'content-type': 'application/json',
      'x-request-id': requestId,
    },
  })
}

function renderWithQuery(node: ReactNode) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(<QueryClientProvider client={queryClient}>{node}</QueryClientProvider>)
}

beforeEach(() => {
  vi.stubGlobal('ResizeObserver', ResizeObserverStub)
  if (!Element.prototype.hasPointerCapture) {
    Element.prototype.hasPointerCapture = () => false
  }
  if (!Element.prototype.setPointerCapture) {
    Element.prototype.setPointerCapture = () => {}
  }
  if (!Element.prototype.releasePointerCapture) {
    Element.prototype.releasePointerCapture = () => {}
  }
  if (!Element.prototype.scrollIntoView) {
    Element.prototype.scrollIntoView = () => {}
  }
  Object.defineProperty(globalThis.navigator, 'clipboard', {
    configurable: true,
    value: { writeText: vi.fn().mockResolvedValue(undefined) },
  })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.clearAllMocks()
  cookiesMock.mockReset()
})

describe('settings-security Zod schemas and param patterns', () => {
  it('validates revokeConsentBodySchema in strict mode with bounds and defaults', () => {
    expect(
      revokeConsentBodySchema.parse({
        purpose: '  optional_analytics  ',
        expected_version: 1,
      }),
    ).toEqual({
      purpose: 'optional_analytics',
      expected_version: 1,
      policy_version: '2026-01',
    })
    expect(
      revokeConsentBodySchema.parse({
        purpose: 'optional_analytics',
        expected_version: 2,
        policy_version: '2026-02',
        reason: null,
      }).reason,
    ).toBeNull()
    expect(
      revokeConsentBodySchema.safeParse({
        purpose: 'optional_analytics',
        expected_version: 1,
        extra: 'blocked',
      }).success,
    ).toBe(false)
    expect(
      revokeConsentBodySchema.safeParse({ purpose: '   ', expected_version: 1 }).success,
    ).toBe(false)
    expect(
      revokeConsentBodySchema.safeParse({ purpose: 'optional_analytics', expected_version: 0 })
        .success,
    ).toBe(false)
    expect(
      revokeConsentBodySchema.safeParse({
        purpose: 'optional_analytics',
        expected_version: 1,
        policy_version: 'p'.repeat(33),
      }).success,
    ).toBe(false)
    expect(
      revokeConsentBodySchema.safeParse({
        purpose: 'optional_analytics',
        expected_version: 1,
        reason: 'r'.repeat(501),
      }).success,
    ).toBe(false)
  })

  it('validates revokeAiConsentBodySchema defaults and strictness', () => {
    expect(revokeAiConsentBodySchema.parse({ expected_version: 1 })).toEqual({
      purpose: 'optional_ai_processing',
      expected_version: 1,
      policy_version: '2026-01',
    })
    expect(revokeAiConsentBodySchema.safeParse({ expected_version: 1.5 }).success).toBe(false)
    expect(
      revokeAiConsentBodySchema.safeParse({ expected_version: 1, tenant_id: TENANT_ID }).success,
    ).toBe(false)
  })

  it('validates grantConsentBodySchema defaults and rejects extra fields', () => {
    expect(grantConsentBodySchema.parse({ expected_version: 2 })).toEqual({
      expected_version: 2,
      policy_version: '2026-01',
    })
    expect(
      grantConsentBodySchema.safeParse({ expected_version: 2, purpose: 'optional_analytics' })
        .success,
    ).toBe(false)
    expect(grantConsentBodySchema.safeParse({ expected_version: 0 }).success).toBe(false)
  })

  it('validates PURPOSE_PARAM_PATTERN and REQUEST_ID_PARAM_PATTERN', () => {
    expect(PURPOSE_PARAM_PATTERN.test('optional_analytics')).toBe(true)
    expect(PURPOSE_PARAM_PATTERN.test('optional_ai_processing')).toBe(true)
    expect(PURPOSE_PARAM_PATTERN.test('../secrets')).toBe(false)
    expect(PURPOSE_PARAM_PATTERN.test('UPPER')).toBe(false)
    expect(PURPOSE_PARAM_PATTERN.test('ab')).toBe(false)
    expect(PURPOSE_PARAM_PATTERN.test('a'.repeat(65))).toBe(false)

    expect(REQUEST_ID_PARAM_PATTERN.test('req-12345678')).toBe(true)
    expect(REQUEST_ID_PARAM_PATTERN.test(IDEMPOTENCY_KEY)).toBe(true)
    expect(REQUEST_ID_PARAM_PATTERN.test('short')).toBe(false)
    expect(REQUEST_ID_PARAM_PATTERN.test('../escape/id')).toBe(false)
    expect(REQUEST_ID_PARAM_PATTERN.test('x'.repeat(129))).toBe(false)
  })
})

describe('settings-security BFF route handlers', () => {
  it('handles GET /bff/settings-security/consents auth, limit clamping, and no-store', async () => {
    await authenticatedStore(false)
    const unauth = await listConsentsRoute(
      new Request('http://localhost:3000/bff/settings-security/consents'),
    )
    expect(unauth.status).toBe(401)
    expect(unauth.headers.get('cache-control')).toContain('no-store')

    await authenticatedStore(true)
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonRes({ data: makeOverview(), request_id: REQUEST_ID }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const expectations = [
      ['999', 'limit=100'],
      ['0', 'limit=1'],
      ['-5', 'limit=1'],
      ['abc', 'limit=50'],
    ] as const
    for (const [rawLimit, expectedQuery] of expectations) {
      fetchMock.mockClear()
      const res = await listConsentsRoute(
        new Request(`http://localhost:3000/bff/settings-security/consents?limit=${rawLimit}`, {
          headers: { 'x-request-id': REQUEST_ID },
        }),
      )
      expect(res.status).toBe(200)
      expect(res.headers.get('cache-control')).toContain('no-store')
      const [url, init] = fetchMock.mock.calls[0] ?? []
      expect(String(url)).toContain(`/api/v1/settings-security/consents?${expectedQuery}`)
      const headers = new Headers(init?.headers)
      expect(headers.get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
      expect(headers.get('x-request-id')).toBe(REQUEST_ID)
    }
  })

  it('guards POST /bff/settings-security/requests and forwards upstream errors', async () => {
    await authenticatedStore(false)
    const unauth = await revokeConsentRoute(
      postReq('/bff/settings-security/requests', {
        purpose: 'optional_analytics',
        expected_version: 1,
      }),
    )
    expect(unauth.status).toBe(401)

    await authenticatedStore(true)
    const csrf = await revokeConsentRoute(
      postReq(
        '/bff/settings-security/requests',
        { purpose: 'optional_analytics', expected_version: 1 },
        { origin: 'https://evil.example' },
      ),
    )
    expect(csrf.status).toBe(403)
    expect((await csrf.json()).error.code).toBe('CSRF_REJECTED')

    const badKey = await revokeConsentRoute(
      postReq(
        '/bff/settings-security/requests',
        { purpose: 'optional_analytics', expected_version: 1 },
        { 'idempotency-key': 'not-a-uuid' },
      ),
    )
    expect(badKey.status).toBe(400)
    expect((await badKey.json()).error.code).toBe('IDEMPOTENCY_KEY_REQUIRED')

    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonRes({
        data: {
          consent_id: CONSENT_ID,
          tenant_id: TENANT_ID,
          purpose: 'optional_analytics',
          decision: 'revoked',
          policy_version: '2026-01',
          version: 2,
          event_name: 'settings_security.revoked.v1',
          correlation_id: REQUEST_ID,
          decided_at: '2026-01-10T10:00:00Z',
          withdrawn_at: '2026-01-10T10:00:00Z',
          replayed: false,
        },
        request_id: REQUEST_ID,
      }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const invalidJson = await revokeConsentRoute(
      rawPostReq('/bff/settings-security/requests', '{bad-json'),
    )
    expect(invalidJson.status).toBe(400)
    expect((await invalidJson.json()).error.code).toBe('INVALID_JSON')
    expect(fetchMock).not.toHaveBeenCalled()

    const ok = await revokeConsentRoute(
      postReq('/bff/settings-security/requests', {
        purpose: 'optional_analytics',
        expected_version: 1,
        reason: 'Audit note',
      }),
    )
    expect(ok.status).toBe(200)
    expect(ok.headers.get('cache-control')).toContain('no-store')
    const [url, init] = fetchMock.mock.calls[0] ?? []
    expect(new URL(String(url)).pathname).toBe('/api/v1/settings-security/requests')
    const headers = new Headers(init?.headers)
    expect(headers.get('idempotency-key')).toBe(IDEMPOTENCY_KEY)
    expect(headers.get('x-request-id')).toBe(REQUEST_ID)
    expect(headers.get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)

    for (const [status, code] of [
      [409, 'VERSION_CONFLICT'],
      [422, 'VALIDATION_ERROR'],
      [500, 'INTERNAL_ERROR'],
    ] as const) {
      fetchMock.mockResolvedValueOnce(
        jsonRes(
          { error: { code, message: `Upstream ${status}` }, request_id: REQUEST_ID },
          status,
        ),
      )
      const upstreamErr = await revokeConsentRoute(
        postReq('/bff/settings-security/requests', {
          purpose: 'optional_analytics',
          expected_version: 1,
        }),
      )
      expect(upstreamErr.status).toBe(status === 500 ? 502 : status)
      expect(upstreamErr.headers.get('cache-control')).toContain('no-store')
      const errBody = await upstreamErr.json()
      expect(errBody.error.code).toBe(status === 500 ? 'UPSTREAM_ERROR' : code)
      if (status === 500) {
        expect(errBody.error.message).toBe('The upstream service returned an error')
      }
    }
  })

  it('guards POST /bff/settings/consent/revoke and forwards to AI revoke endpoint', async () => {
    await authenticatedStore(false)
    expect(
      (await revokeAiConsentRoute(postReq('/bff/settings/consent/revoke', { expected_version: 1 })))
        .status,
    ).toBe(401)

    await authenticatedStore(true)
    expect(
      (
        await revokeAiConsentRoute(
          postReq(
            '/bff/settings/consent/revoke',
            { expected_version: 1 },
            { origin: 'https://attacker.example' },
          ),
        )
      ).status,
    ).toBe(403)
    expect(
      (
        await revokeAiConsentRoute(
          postReq('/bff/settings/consent/revoke', { expected_version: 1 }, { 'idempotency-key': '' }),
        )
      ).status,
    ).toBe(400)

    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonRes({
        data: {
          consent_id: CONSENT_ID,
          tenant_id: TENANT_ID,
          purpose: 'optional_ai_processing',
          decision: 'revoked',
          policy_version: '2026-01',
          version: 2,
          event_name: 'privacy.ai_consent_revoked.v1',
          correlation_id: REQUEST_ID,
          decided_at: '2026-01-10T10:00:00Z',
          withdrawn_at: '2026-01-10T10:00:00Z',
          replayed: false,
        },
        request_id: REQUEST_ID,
      }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const badJson = await revokeAiConsentRoute(
      rawPostReq('/bff/settings/consent/revoke', 'not-json'),
    )
    expect(badJson.status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()

    const ok = await revokeAiConsentRoute(
      postReq('/bff/settings/consent/revoke', { expected_version: 1 }),
    )
    expect(ok.status).toBe(200)
    expect(ok.headers.get('cache-control')).toContain('no-store')
    const [url, init] = fetchMock.mock.calls[0] ?? []
    expect(new URL(String(url)).pathname).toBe('/api/v1/settings/consent/revoke')
    const headers = new Headers(init?.headers)
    expect(headers.get('idempotency-key')).toBe(IDEMPOTENCY_KEY)
    expect(headers.get('x-request-id')).toBe(REQUEST_ID)
  })

  it('guards grant, enforcement, and lookup routes including CSRF, traversal, and headers', async () => {
    await authenticatedStore(true)
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonRes({ data: makeEnforcement(), request_id: REQUEST_ID }),
    )
    vi.stubGlobal('fetch', fetchMock)

    expect(
      (
        await grantConsentRoute(
          postReq('/bff/settings-security/consents/..%2Fadmin/grant', { expected_version: 1 }),
          { params: Promise.resolve({ purpose: '../admin' }) },
        )
      ).status,
    ).toBe(400)
    expect(
      (
        await grantConsentRoute(
          postReq(
            '/bff/settings-security/consents/optional_analytics/grant',
            { expected_version: 2 },
            { origin: 'https://evil.example' },
          ),
          { params: Promise.resolve({ purpose: 'optional_analytics' }) },
        )
      ).status,
    ).toBe(403)
    expect(
      (
        await grantConsentRoute(
          postReq(
            '/bff/settings-security/consents/optional_analytics/grant',
            { expected_version: 2 },
            { 'idempotency-key': '' },
          ),
          { params: Promise.resolve({ purpose: 'optional_analytics' }) },
        )
      ).status,
    ).toBe(400)
    expect(
      (
        await grantConsentRoute(
          postReq(
            '/bff/settings-security/consents/optional_analytics/grant',
            { expected_version: 2 },
            { 'idempotency-key': 'bad-uuid' },
          ),
          { params: Promise.resolve({ purpose: 'optional_analytics' }) },
        )
      ).status,
    ).toBe(400)
    expect(
      (
        await grantConsentRoute(
          rawPostReq('/bff/settings-security/consents/optional_analytics/grant', '{broken'),
          { params: Promise.resolve({ purpose: 'optional_analytics' }) },
        )
      ).status,
    ).toBe(400)
    expect(
      (
        await enforcementRoute(
          new Request('http://localhost:3000/bff/settings-security/consents/x/enforcement'),
          { params: Promise.resolve({ purpose: '../secrets' }) },
        )
      ).status,
    ).toBe(400)
    expect(
      (
        await lookupRequestRoute(
          new Request('http://localhost:3000/bff/settings-security/requests/bad'),
          { params: Promise.resolve({ requestId: '../etc/passwd' }) },
        )
      ).status,
    ).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()

    await authenticatedStore(false)
    expect(
      (
        await grantConsentRoute(
          postReq('/bff/settings-security/consents/optional_analytics/grant', {
            expected_version: 2,
          }),
          { params: Promise.resolve({ purpose: 'optional_analytics' }) },
        )
      ).status,
    ).toBe(401)
    expect(
      (
        await enforcementRoute(
          new Request(
            'http://localhost:3000/bff/settings-security/consents/optional_analytics/enforcement',
          ),
          { params: Promise.resolve({ purpose: 'optional_analytics' }) },
        )
      ).status,
    ).toBe(401)
    expect(
      (
        await lookupRequestRoute(
          new Request(`http://localhost:3000/bff/settings-security/requests/${REQUEST_ID}`),
          { params: Promise.resolve({ requestId: REQUEST_ID }) },
        )
      ).status,
    ).toBe(401)

    await authenticatedStore(true)
    fetchMock.mockClear()
    const okGrant = await grantConsentRoute(
      postReq('/bff/settings-security/consents/optional_analytics/grant', {
        expected_version: 2,
      }),
      { params: Promise.resolve({ purpose: 'optional_analytics' }) },
    )
    expect(okGrant.status).toBe(200)
    expect(okGrant.headers.get('cache-control')).toContain('no-store')
    const [grantUrl, grantInit] = fetchMock.mock.calls[0] ?? []
    expect(new URL(String(grantUrl)).pathname).toBe(
      '/api/v1/settings-security/consents/optional_analytics/grant',
    )
    expect(JSON.parse(String(grantInit?.body))).toEqual({
      expected_version: 2,
      policy_version: '2026-01',
    })
    expect(new Headers(grantInit?.headers).get('idempotency-key')).toBe(IDEMPOTENCY_KEY)
    expect(new Headers(grantInit?.headers).get('x-request-id')).toBe(REQUEST_ID)

    fetchMock.mockClear()
    const okEnforcement = await enforcementRoute(
      new Request(
        'http://localhost:3000/bff/settings-security/consents/optional_ai_processing/enforcement',
        { headers: { 'x-request-id': REQUEST_ID } },
      ),
      { params: Promise.resolve({ purpose: 'optional_ai_processing' }) },
    )
    expect(okEnforcement.status).toBe(200)
    expect(okEnforcement.headers.get('cache-control')).toContain('no-store')
    const [enfUrl, enfInit] = fetchMock.mock.calls[0] ?? []
    expect(new URL(String(enfUrl)).pathname).toBe(
      '/api/v1/settings-security/consents/optional_ai_processing/enforcement',
    )
    expect(new Headers(enfInit?.headers).get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
    expect(new Headers(enfInit?.headers).get('x-request-id')).toBe(REQUEST_ID)

    fetchMock.mockClear()
    const okLookup = await lookupRequestRoute(
      new Request(`http://localhost:3000/bff/settings-security/requests/${REQUEST_ID}`, {
        headers: { 'x-request-id': REQUEST_ID },
      }),
      { params: Promise.resolve({ requestId: REQUEST_ID }) },
    )
    expect(okLookup.status).toBe(200)
    expect(okLookup.headers.get('cache-control')).toContain('no-store')
    const [lookupUrl, lookupInit] = fetchMock.mock.calls[0] ?? []
    expect(new URL(String(lookupUrl)).pathname).toBe(
      `/api/v1/settings-security/requests/${REQUEST_ID}`,
    )
    expect(new Headers(lookupInit?.headers).get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
    expect(new Headers(lookupInit?.headers).get('x-request-id')).toBe(REQUEST_ID)
  })
})

describe('PrivacySecurityPage', () => {
  it('renders read-only banner and disables controls when can_manage_consent is false', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement(), request_id: REQUEST_ID })
        }
        return jsonRes({
          data: makeOverview({ actor_role: 'member', can_manage_consent: false }),
          request_id: REQUEST_ID,
        })
      }),
    )

    renderWithQuery(<PrivacySecurityPage />)

    expect(await screen.findByText('Read-only access')).toBeTruthy()
    expect(screen.getByText('Allowed')).toBeTruthy()
    const row = screen.getByTestId('consent-row-optional_analytics')
    expect(within(row).getByRole('button', { name: 'Revoke consent' })).toHaveProperty(
      'disabled',
      true,
    )
  })

  it('reuses Idempotency-Key on retry with identical payload and rotates when payload changes', async () => {
    const user = userEvent.setup()
    const attempts: Array<{ key: string | null; requestId: string | null; body: unknown }> = []

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (init?.method === 'POST' && url.includes('/bff/settings-security/requests')) {
          const headers = new Headers(init.headers)
          attempts.push({
            key: headers.get('idempotency-key'),
            requestId: headers.get('x-request-id'),
            body: JSON.parse(String(init.body)),
          })
          return jsonRes(
            { error: { code: 'INTERNAL_ERROR', message: 'Temporary failure' } },
            500,
          )
        }
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        return jsonRes({ data: makeOverview() })
      }),
    )

    renderWithQuery(<PrivacySecurityPage />)
    const row = await screen.findByTestId('consent-row-optional_analytics')
    await user.click(within(row).getByRole('button', { name: 'Revoke consent' }))
    const reasonInput = screen.getByLabelText('Reason (optional)')
    await user.type(reasonInput, 'Retry check')
    await user.click(screen.getByRole('button', { name: 'Confirm revocation' }))
    await screen.findByText('INTERNAL_ERROR')

    await user.click(screen.getByRole('button', { name: 'Confirm revocation' }))
    await waitFor(() => {
      expect(attempts).toHaveLength(2)
    })
    expect(attempts[0]?.key).toBe(attempts[1]?.key)
    expect(attempts[0]?.requestId).not.toBe(attempts[1]?.requestId)

    await user.clear(reasonInput)
    await user.type(reasonInput, 'Modified note')
    await user.click(screen.getByRole('button', { name: 'Confirm revocation' }))
    await waitFor(() => {
      expect(attempts).toHaveLength(3)
    })
    expect(attempts[2]?.key).not.toBe(attempts[1]?.key)
  })

  it('revokes consent via dialog, refreshes overview, and supports restore flow', async () => {
    const user = userEvent.setup()
    let current = makeOverview()
    const calls: Array<{ url: string; method: string; key: string | null; body: unknown }> = []

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        const method = init?.method ?? 'GET'
        const headers = new Headers(init?.headers)
        if (method === 'POST' && url.includes('/bff/settings-security/requests')) {
          const body = JSON.parse(String(init?.body))
          calls.push({ url, method, key: headers.get('idempotency-key'), body })
          current = makeOverview({
            items: makeItems().map((item) =>
              item.purpose === 'optional_analytics'
                ? {
                    ...item,
                    decision: 'revoked',
                    version: 2,
                    withdrawn_at: '2026-01-10T10:00:00Z',
                  }
                : item,
            ),
          })
          return jsonRes({
            data: {
              consent_id: CONSENT_ID,
              tenant_id: TENANT_ID,
              purpose: 'optional_analytics',
              decision: 'revoked',
              policy_version: '2026-01',
              version: 2,
              event_name: 'settings_security.revoked.v1',
              correlation_id: REQUEST_ID,
              decided_at: '2026-01-10T10:00:00Z',
              withdrawn_at: '2026-01-10T10:00:00Z',
              replayed: false,
            },
          })
        }
        if (method === 'POST' && url.includes('/consents/optional_analytics/grant')) {
          const body = JSON.parse(String(init?.body))
          calls.push({ url, method, key: headers.get('idempotency-key'), body })
          current = makeOverview({
            items: makeItems().map((item) =>
              item.purpose === 'optional_analytics'
                ? { ...item, decision: 'granted', version: 3, withdrawn_at: null }
                : item,
            ),
          })
          return jsonRes({
            data: {
              consent_id: CONSENT_ID,
              tenant_id: TENANT_ID,
              purpose: 'optional_analytics',
              decision: 'granted',
              policy_version: '2026-01',
              version: 3,
              event_name: 'settings_security.granted.v1',
              correlation_id: REQUEST_ID,
              decided_at: '2026-01-10T10:05:00Z',
              withdrawn_at: null,
              replayed: false,
            },
          })
        }
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        return jsonRes({ data: current })
      }),
    )

    renderWithQuery(<PrivacySecurityPage />)
    const row = await screen.findByTestId('consent-row-optional_analytics')
    await user.click(within(row).getByRole('button', { name: 'Revoke consent' }))
    await user.type(screen.getByLabelText('Reason (optional)'), 'Stop tracking')
    await user.click(screen.getByRole('button', { name: 'Confirm revocation' }))

    await waitFor(() => {
      expect(screen.getByTestId('consent-status-optional_analytics').textContent).toBe('Revoked')
    })
    expect(calls[0]?.key).toMatch(/^[0-9a-f-]{36}$/)
    expect(calls[0]?.body).toEqual({
      purpose: 'optional_analytics',
      expected_version: 1,
      policy_version: '2026-01',
      reason: 'Stop tracking',
    })
    expect(toastMock.success).toHaveBeenCalledWith('Optional analytics revoked')

    const revokedRow = screen.getByTestId('consent-row-optional_analytics')
    await user.click(within(revokedRow).getByRole('button', { name: 'Restore consent' }))
    await user.type(screen.getByLabelText('Reason (optional)'), 'Re-enable analytics')
    await user.click(screen.getByRole('button', { name: 'Confirm grant' }))

    await waitFor(() => {
      expect(screen.getByTestId('consent-status-optional_analytics').textContent).toBe('Granted')
    })
    expect(calls[1]?.body).toEqual({
      expected_version: 2,
      policy_version: '2026-01',
      reason: 'Re-enable analytics',
    })
    expect(toastMock.success).toHaveBeenCalledWith('Optional analytics granted')
  })

  it('shows overview load error with Try again recovery', async () => {
    const user = userEvent.setup()
    let fail = true

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        if (fail) {
          return jsonRes(
            { error: { code: 'INTERNAL_ERROR', message: 'Database unavailable' } },
            500,
          )
        }
        return jsonRes({ data: makeOverview() })
      }),
    )

    renderWithQuery(<PrivacySecurityPage />)
    expect(await screen.findByText('Unable to load privacy controls')).toBeTruthy()
    expect(screen.getByText('Database unavailable')).toBeTruthy()

    fail = false
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByTestId('consent-row-optional_analytics')).toBeTruthy()
  })

  it('shows VERSION_CONFLICT error and reload action on 409 response', async () => {
    const user = userEvent.setup()
    let overviewCalls = 0

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (init?.method === 'POST') {
          return jsonRes(
            {
              error: {
                code: 'VERSION_CONFLICT',
                message: 'Consent was updated by another request',
              },
              request_id: REQUEST_ID,
            },
            409,
          )
        }
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        overviewCalls += 1
        return jsonRes({ data: makeOverview() })
      }),
    )

    renderWithQuery(<PrivacySecurityPage />)
    const row = await screen.findByTestId('consent-row-optional_analytics')
    await user.click(within(row).getByRole('button', { name: 'Revoke consent' }))
    await user.click(screen.getByRole('button', { name: 'Confirm revocation' }))

    expect(await screen.findByText('VERSION_CONFLICT')).toBeTruthy()
    expect(screen.getByText('Consent was updated by another request')).toBeTruthy()
    const beforeReload = overviewCalls
    await user.click(screen.getByRole('button', { name: 'Reload latest state' }))

    await waitFor(() => {
      expect(overviewCalls).toBeGreaterThan(beforeReload)
    })
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('renders audit history tab and handles lookup validation, found, not-found, and API error', async () => {
    const user = userEvent.setup()
    const historyEntry = {
      consent_id: CONSENT_ID,
      tenant_id: TENANT_ID,
      user_id: USER_ID,
      purpose: 'optional_analytics',
      purpose_label: 'Optional analytics',
      policy_version: '2026-01',
      decision: 'revoked' as const,
      version: 2,
      reason: 'Audit lookup check',
      event_name: 'settings_security.revoked.v1',
      correlation_id: REQUEST_ID,
      decided_at: '2026-01-10T10:00:00Z',
      withdrawn_at: '2026-01-10T10:00:00Z',
    }

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.includes(`/requests/${REQUEST_ID}`)) {
          return jsonRes({ data: { found: true, record: historyEntry } })
        }
        if (url.includes('/requests/missing-id-12345')) {
          return jsonRes({ data: { found: false, record: null } })
        }
        if (url.includes('/requests/error-id-123456')) {
          return jsonRes(
            { error: { code: 'INTERNAL_ERROR', message: 'Lookup service down' } },
            500,
          )
        }
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        return jsonRes({ data: makeOverview({ history: [historyEntry] }) })
      }),
    )

    renderWithQuery(<PrivacySecurityPage />)
    await screen.findByTestId('consent-row-optional_analytics')
    await user.click(screen.getByRole('tab', { name: /audit history/i }))

    expect(await screen.findByTestId('consent-history-list')).toBeTruthy()
    expect(screen.getByTestId('consent-history-entry').getAttribute('data-correlation-id')).toBe(
      REQUEST_ID,
    )

    const input = screen.getByLabelText('Request ID')
    await user.type(input, 'bad')
    await user.click(screen.getByRole('button', { name: /verify id/i }))
    expect(await screen.findByText(/enter a valid request id/i)).toBeTruthy()

    await user.clear(input)
    await user.type(input, REQUEST_ID)
    await user.click(screen.getByRole('button', { name: /verify id/i }))
    expect(await screen.findByText('Committed record found')).toBeTruthy()

    await user.clear(input)
    await user.type(input, 'missing-id-12345')
    await user.click(screen.getByRole('button', { name: /verify id/i }))
    expect(
      await screen.findByText(
        'No consent decision was recorded for that request ID in this workspace.',
      ),
    ).toBeTruthy()

    await user.clear(input)
    await user.type(input, 'error-id-123456')
    await user.click(screen.getByRole('button', { name: /verify id/i }))
    expect(await screen.findByText('Lookup service down')).toBeTruthy()
  })
})

describe('AiConsentRevokePage', () => {
  it('displays live gate badge, revokes AI consent with exact payload/headers, restores, and switches purpose', async () => {
    const user = userEvent.setup()
    let aiRevoked = false
    let aiVersion = 1
    const requestedEnforcements: string[] = []
    const revokeCalls: Array<{
      body: unknown
      idempotencyKey: string | null
      requestId: string | null
    }> = []
    const grantCalls: Array<{ url: string; body: unknown; idempotencyKey: string | null }> = []

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        const headers = new Headers(init?.headers)
        if (init?.method === 'POST' && url.includes('/bff/settings/consent/revoke')) {
          revokeCalls.push({
            body: JSON.parse(String(init.body)),
            idempotencyKey: headers.get('idempotency-key'),
            requestId: headers.get('x-request-id'),
          })
          aiRevoked = true
          aiVersion = 2
          return jsonRes({
            data: {
              consent_id: CONSENT_ID,
              tenant_id: TENANT_ID,
              purpose: 'optional_ai_processing',
              decision: 'revoked',
              policy_version: '2026-01',
              version: 2,
              event_name: 'privacy.ai_consent_revoked.v1',
              correlation_id: REQUEST_ID,
              decided_at: '2026-01-10T10:00:00Z',
              withdrawn_at: '2026-01-10T10:00:00Z',
              replayed: false,
            },
          })
        }
        if (
          init?.method === 'POST' &&
          url.includes('/bff/settings-security/consents/optional_ai_processing/grant')
        ) {
          grantCalls.push({
            url,
            body: JSON.parse(String(init.body)),
            idempotencyKey: headers.get('idempotency-key'),
          })
          aiRevoked = false
          aiVersion = 3
          return jsonRes({
            data: {
              consent_id: CONSENT_ID,
              tenant_id: TENANT_ID,
              purpose: 'optional_ai_processing',
              decision: 'granted',
              policy_version: '2026-01',
              version: 3,
              event_name: 'settings_security.granted.v1',
              correlation_id: REQUEST_ID,
              decided_at: '2026-01-10T10:05:00Z',
              withdrawn_at: null,
              replayed: false,
            },
          })
        }
        if (url.includes('/enforcement')) {
          requestedEnforcements.push(url)
          if (url.includes('optional_ai_training')) {
            return jsonRes({
              data: makeEnforcement({
                purpose: 'optional_ai_training',
                allowed: true,
                decision: 'granted',
                version: 1,
                withdrawn_at: null,
              }),
            })
          }
          return jsonRes({
            data: makeEnforcement({
              purpose: 'optional_ai_processing',
              allowed: !aiRevoked,
              decision: aiRevoked ? 'revoked' : 'granted',
              version: aiVersion,
              withdrawn_at: aiRevoked ? '2026-01-10T10:00:00Z' : null,
            }),
          })
        }
        return jsonRes({
          data: makeOverview({
            items: makeItems().map((item) =>
              item.purpose === 'optional_ai_processing'
                ? {
                    ...item,
                    decision: aiRevoked ? 'revoked' : 'granted',
                    version: aiVersion,
                    withdrawn_at: aiRevoked ? '2026-01-10T10:00:00Z' : null,
                  }
                : item,
            ),
          }),
        })
      }),
    )

    renderWithQuery(<AiConsentRevokePage />)
    expect((await screen.findByTestId('ai-gate-badge')).textContent).toBe('Allowed (Granted)')

    await user.type(screen.getByLabelText('Reason (optional)'), 'Pause AI now')
    await user.click(screen.getByRole('button', { name: 'Revoke AI consent' }))

    const receipt = await screen.findByTestId('ai-consent-receipt')
    expect(within(receipt).getByText('Decision committed and verified')).toBeTruthy()
    expect(within(receipt).getByText(/privacy\.ai_consent_revoked\.v1/)).toBeTruthy()
    expect(
      within(receipt).getByTestId('ai-receipt-correlation-id').getAttribute('data-correlation-id'),
    ).toBe(REQUEST_ID)
    expect(revokeCalls).toHaveLength(1)
    expect(revokeCalls[0]?.body).toEqual({
      purpose: 'optional_ai_processing',
      expected_version: 1,
      policy_version: '2026-01',
      reason: 'Pause AI now',
    })
    expect(revokeCalls[0]?.idempotencyKey).toMatch(/^[0-9a-f-]{36}$/)
    expect(revokeCalls[0]?.requestId).toMatch(/^[0-9a-f-]{36}$/)
    await waitFor(() => {
      expect(screen.getByTestId('ai-gate-badge').textContent).toBe('Blocked (Revoked)')
    })

    await user.click(screen.getByRole('button', { name: 'Restore AI consent' }))
    await waitFor(() => {
      expect(screen.getByTestId('ai-gate-badge').textContent).toBe('Allowed (Granted)')
    })
    expect(grantCalls).toHaveLength(1)
    expect(grantCalls[0]?.body).toEqual({
      expected_version: 2,
      policy_version: '2026-01',
      reason: null,
    })

    await user.click(screen.getByRole('combobox', { name: 'AI processing purpose' }))
    await user.click(screen.getByRole('option', { name: 'Optional AI model improvement' }))

    await waitFor(() => {
      expect(requestedEnforcements.some((u) => u.includes('optional_ai_training'))).toBe(true)
    })
    expect(screen.queryByTestId('ai-consent-receipt')).toBeNull()
  })

  it('shows read-only state and disables action when can_manage_consent is false', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        return jsonRes({
          data: makeOverview({ actor_role: 'member', can_manage_consent: false }),
        })
      }),
    )

    renderWithQuery(<AiConsentRevokePage />)
    expect(await screen.findByText('Read-only access')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Revoke AI consent' })).toHaveProperty(
      'disabled',
      true,
    )
  })

  it('shows error alert with Reload state and omits receipt when revoke fails', async () => {
    const user = userEvent.setup()
    let overviewCalls = 0

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (init?.method === 'POST' && url.includes('/bff/settings/consent/revoke')) {
          return jsonRes(
            {
              error: { code: 'VERSION_CONFLICT', message: 'AI consent already updated' },
              request_id: REQUEST_ID,
            },
            409,
          )
        }
        if (url.includes('/enforcement')) {
          return jsonRes({ data: makeEnforcement() })
        }
        overviewCalls += 1
        return jsonRes({ data: makeOverview() })
      }),
    )

    renderWithQuery(<AiConsentRevokePage />)
    await screen.findByTestId('ai-gate-badge')
    await user.click(screen.getByRole('button', { name: 'Revoke AI consent' }))

    expect(await screen.findByText('VERSION_CONFLICT')).toBeTruthy()
    expect(screen.getByText('AI consent already updated')).toBeTruthy()
    expect(screen.queryByTestId('ai-consent-receipt')).toBeNull()

    const beforeReload = overviewCalls
    await user.click(screen.getByRole('button', { name: 'Reload state' }))
    await waitFor(() => {
      expect(overviewCalls).toBeGreaterThan(beforeReload)
    })
  })
})
