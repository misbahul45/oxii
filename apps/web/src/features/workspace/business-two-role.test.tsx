import '@testing-library/jest-dom/vitest'
import type { ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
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
  usePathname: () => '/workspace',
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), refresh: vi.fn() }),
}))
vi.mock('sonner', () => ({ toast: toastMock }))

import { GET as getBusinessRoute, POST as postBusinessRoute } from '@/app/bff/business/route'
import { GET as getIsolationRoute, POST as postIsolationRoute } from '@/app/bff/isolation/route'
import { GET as getProfileRoute, POST as postProfileRoute } from '@/app/bff/profile/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

import { WorkspacePage } from './components/workspace-page'
import { clearTenantCache } from './hooks/use-workspace'
import {
  businessProfileUpdateBodySchema,
  businessProvisionBodySchema,
  isolationAuditBodySchema,
  type BusinessProfile,
  type IsolationStatus,
  type WorkspaceDetail,
} from './schemas/workspace.schema'

const BACKEND_TOKEN = 'backend-secret-token-fg04-0123456789'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const BRANCH_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'
const CONFLICT_ID = '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const REQUEST_ID = 'req-fg04-valid-12345678'

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

function makeWorkspace(overrides: Partial<WorkspaceDetail> = {}): WorkspaceDetail {
  return {
    id: TENANT_ID,
    tenant_id: TENANT_ID,
    name: 'Toko Sumber Rejeki',
    slug: 'toko-sumber-rejeki',
    workspace_slug: 'toko-sumber-rejeki',
    status: 'active',
    version: 2,
    membership_role: 'owner',
    membership_status: 'active',
    currency: 'IDR',
    timezone: 'Asia/Jakarta',
    business_hours: {},
    branches: [{ id: BRANCH_ID, tenant_id: TENANT_ID, name: 'Cabang Pusat', code: 'HQ-01' }],
    ...overrides,
  }
}

function makeProfile(overrides: Partial<BusinessProfile> = {}): BusinessProfile {
  return {
    business_id: TENANT_ID,
    owner_user_id: USER_ID,
    business_name: 'Toko Sumber Rejeki',
    business_category: 'retail',
    details: {
      location: 'Jakarta Selatan',
      description: 'Kebutuhan rumah tangga harian',
      target_monthly_revenue: '50000000',
    },
    onboarding_status: 'CONFIRMED',
    status: 'ACTIVE',
    ownership_status: 'verified',
    currency: 'IDR',
    timezone: 'Asia/Jakarta',
    version: 2,
    created_at: '2026-12-01T00:00:00Z',
    updated_at: '2026-12-10T00:00:00Z',
    ...overrides,
  }
}

function makeIsolation(overrides: Partial<IsolationStatus> = {}): IsolationStatus {
  return {
    user_id: USER_ID,
    business_id: TENANT_ID,
    ownership_status: 'verified',
    rls_tables_active: 17,
    historical_orders_count: 14,
    historical_transactions_count: 29,
    conflicts: [],
    checked_at: '2026-12-30T00:00:00Z',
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

function getReq(path: string, headers: Record<string, string> = {}): Request {
  return new Request(`http://localhost:3000${path}`, {
    method: 'GET',
    headers: { 'x-request-id': REQUEST_ID, ...headers },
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
  return {
    queryClient,
    ...render(<QueryClientProvider client={queryClient}>{node}</QueryClientProvider>),
  }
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
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.clearAllMocks()
  cookiesMock.mockReset()
})

describe('FG-04 two-role Zod schemas', () => {
  it('validates businessProvisionBodySchema strictly with defaults', () => {
    expect(businessProvisionBodySchema.parse({})).toEqual({
      business_category: 'retail',
      timezone: 'Asia/Jakarta',
      currency: 'IDR',
    })
    expect(
      businessProvisionBodySchema.safeParse({
        business_name: 'Toko Baru',
        business_category: 'services',
        timezone: 'Asia/Makassar',
        currency: 'IDR',
      }).success,
    ).toBe(true)
    for (const extra of ['tenant_id', 'business_id', 'owner_user_id', 'role']) {
      expect(businessProvisionBodySchema.safeParse({ [extra]: TENANT_ID }).success).toBe(false)
    }
    expect(businessProvisionBodySchema.safeParse({ currency: 'USD' }).success).toBe(false)
    expect(businessProvisionBodySchema.safeParse({ timezone: 'Mars/Olympus' }).success).toBe(false)
  })

  it('validates businessProfileUpdateBodySchema strictly with revenue and length bounds', () => {
    expect(
      businessProfileUpdateBodySchema.parse({
        expected_version: 1,
        location: 'Jakarta',
        target_monthly_revenue: '12500.50',
      }),
    ).toEqual({
      expected_version: 1,
      location: 'Jakarta',
      target_monthly_revenue: '12500.50',
      confirm: true,
    })
    expect(
      businessProfileUpdateBodySchema.safeParse({
        expected_version: 1,
        target_monthly_revenue: '',
        location: null,
        description: null,
      }).success,
    ).toBe(true)
    expect(businessProfileUpdateBodySchema.safeParse({ expected_version: 0 }).success).toBe(false)
    for (const badRevenue of [
      '-1',
      '12.345',
      '1e5',
      '+100',
      '1_000',
      'abc',
      'NaN',
      '9'.repeat(65),
    ]) {
      expect(
        businessProfileUpdateBodySchema.safeParse({
          expected_version: 1,
          target_monthly_revenue: badRevenue,
        }).success,
      ).toBe(false)
    }
    expect(
      businessProfileUpdateBodySchema.safeParse({
        expected_version: 1,
        location: 'x'.repeat(201),
      }).success,
    ).toBe(false)
    expect(
      businessProfileUpdateBodySchema.safeParse({
        expected_version: 1,
        description: 'y'.repeat(501),
      }).success,
    ).toBe(false)
    for (const extra of ['tenant_id', 'business_id', 'owner_user_id', 'role']) {
      expect(
        businessProfileUpdateBodySchema.safeParse({ expected_version: 1, [extra]: 'spoof' })
          .success,
      ).toBe(false)
    }
  })

  it('validates isolationAuditBodySchema strictly', () => {
    expect(isolationAuditBodySchema.parse({})).toEqual({ dry_run: false })
    expect(isolationAuditBodySchema.parse({ dry_run: true })).toEqual({ dry_run: true })
    for (const extra of ['tenant_id', 'business_id', 'owner_user_id', 'role']) {
      expect(isolationAuditBodySchema.safeParse({ [extra]: 'spoof' }).success).toBe(false)
    }
  })
})

describe('FG-04 BFF route handlers', () => {
  const routes = [
    {
      name: '/bff/business',
      path: '/bff/business',
      upstreamPath: '/api/v1/business',
      get: getBusinessRoute,
      post: postBusinessRoute,
      validBody: { business_name: 'Toko Alpha', business_category: 'retail' },
      responseData: {
        business_id: TENANT_ID,
        owner_user_id: USER_ID,
        ownership_status: 'verified',
        onboarding_status: 'CONFIRMED',
        status: 'ACTIVE',
        created: false,
        profile: makeProfile(),
      },
    },
    {
      name: '/bff/profile',
      path: '/bff/profile',
      upstreamPath: '/api/v1/profile',
      get: getProfileRoute,
      post: postProfileRoute,
      validBody: { expected_version: 2, business_name: 'Toko Updated' },
      responseData: makeProfile(),
    },
    {
      name: '/bff/isolation',
      path: '/bff/isolation',
      upstreamPath: '/api/v1/isolation',
      get: getIsolationRoute,
      post: postIsolationRoute,
      validBody: { dry_run: false },
      responseData: makeIsolation(),
    },
  ]

  for (const route of routes) {
    it(`${route.name} GET rejects unauthenticated with 401 and no-store`, async () => {
      await authenticatedStore(false)
      const fetchMock = vi.fn()
      vi.stubGlobal('fetch', fetchMock)

      const res = await route.get(getReq(route.path))
      expect(res.status).toBe(401)
      expect(res.headers.get('cache-control')).toContain('no-store')
      expect(fetchMock).not.toHaveBeenCalled()
    })

    it(`${route.name} GET forwards Authorization, request-id, and upstream 403 with no-store`, async () => {
      await authenticatedStore(true)
      const fetchMock = vi
        .fn()
        .mockResolvedValueOnce(
          jsonRes({ data: route.responseData, request_id: REQUEST_ID }, 200, REQUEST_ID),
        )
      vi.stubGlobal('fetch', fetchMock)

      const res = await route.get(getReq(route.path))
      expect(res.status).toBe(200)
      expect(res.headers.get('cache-control')).toContain('no-store')
      expect(fetchMock).toHaveBeenCalledTimes(1)
      const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
      expect(url.endsWith(route.upstreamPath)).toBe(true)
      const headers = new Headers(init.headers)
      expect(headers.get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
      expect(headers.get('x-request-id')).toBe(REQUEST_ID)

      fetchMock.mockResolvedValueOnce(
        jsonRes(
          { error: { code: 'FORBIDDEN', message: 'Quarantined' }, request_id: REQUEST_ID },
          403,
          REQUEST_ID,
        ),
      )
      const forbiddenRes = await route.get(getReq(route.path))
      expect(forbiddenRes.status).toBe(403)
      expect(forbiddenRes.headers.get('cache-control')).toContain('no-store')
      expect(await forbiddenRes.json()).toMatchObject({ error: { code: 'FORBIDDEN' } })
    })

    it(`${route.name} POST enforces CSRF, missing origin, Idempotency-Key, valid JSON, and auth`, async () => {
      const fetchMock = vi.fn()
      vi.stubGlobal('fetch', fetchMock)

      await authenticatedStore(true)
      const csrfRes = await route.post(
        postReq(route.path, route.validBody, { origin: 'https://evil.example' }),
      )
      expect(csrfRes.status).toBe(403)
      expect(csrfRes.headers.get('cache-control')).toContain('no-store')

      const missingOriginReq = new Request(`http://localhost:3000${route.path}`, {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'idempotency-key': IDEMPOTENCY_KEY,
          'x-request-id': REQUEST_ID,
        },
        body: JSON.stringify(route.validBody),
      })
      const missingOriginRes = await route.post(missingOriginReq)
      expect(missingOriginRes.status).toBe(403)
      expect(missingOriginRes.headers.get('cache-control')).toContain('no-store')

      const missingKeyRes = await route.post(
        postReq(route.path, route.validBody, { 'idempotency-key': '' }),
      )
      expect(missingKeyRes.status).toBe(400)

      const invalidKeyRes = await route.post(
        postReq(route.path, route.validBody, { 'idempotency-key': 'not-a-uuid' }),
      )
      expect(invalidKeyRes.status).toBe(400)

      const badJsonRes = await route.post(rawPostReq(route.path, '{invalid-json'))
      expect(badJsonRes.status).toBe(400)

      const extraFieldRes = await route.post(
        postReq(route.path, { ...route.validBody, tenant_id: TENANT_ID }),
      )
      expect(extraFieldRes.status).toBe(400)

      await authenticatedStore(false)
      const unauthRes = await route.post(postReq(route.path, route.validBody))
      expect(unauthRes.status).toBe(401)
      expect(unauthRes.headers.get('cache-control')).toContain('no-store')

      expect(fetchMock).not.toHaveBeenCalled()
    })

    it(`${route.name} POST forwards Authorization, Idempotency-Key, x-request-id, and upstream 409`, async () => {
      await authenticatedStore(true)
      const fetchMock = vi
        .fn()
        .mockResolvedValueOnce(
          jsonRes({ data: route.responseData, request_id: REQUEST_ID }, 200, REQUEST_ID),
        )
      vi.stubGlobal('fetch', fetchMock)

      const res = await route.post(postReq(route.path, route.validBody))
      expect(res.status).toBe(200)
      expect(res.headers.get('cache-control')).toContain('no-store')
      expect(fetchMock).toHaveBeenCalledTimes(1)
      const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
      expect(url.endsWith(route.upstreamPath)).toBe(true)
      const headers = new Headers(init.headers)
      expect(headers.get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
      expect(headers.get('idempotency-key')).toBe(IDEMPOTENCY_KEY)
      expect(headers.get('x-request-id')).toBe(REQUEST_ID)

      fetchMock.mockResolvedValueOnce(
        jsonRes(
          { error: { code: 'VERSION_CONFLICT', message: 'Stale' }, request_id: REQUEST_ID },
          409,
          REQUEST_ID,
        ),
      )
      const conflictRes = await route.post(postReq(route.path, route.validBody))
      expect(conflictRes.status).toBe(409)
      expect(conflictRes.headers.get('cache-control')).toContain('no-store')
      expect(await conflictRes.json()).toMatchObject({ error: { code: 'VERSION_CONFLICT' } })
    })
  }
})

describe('clearTenantCache', () => {
  it('cancels active queries and clears every cached tenant key', async () => {
    const queryClient = new QueryClient()
    const cancelSpy = vi.spyOn(queryClient, 'cancelQueries')
    const keys = [
      ['copilot', 'snapshot'],
      ['settings-security', 'consents'],
      ['team', 'members'],
      ['knowledge', 'documents'],
      ['memory', 'items'],
      ['business', 'profile'],
    ]
    for (const key of keys) {
      queryClient.setQueryData(key, { cached: true })
    }

    await clearTenantCache(queryClient)

    expect(cancelSpy).toHaveBeenCalledTimes(1)
    for (const key of keys) {
      expect(queryClient.getQueryData(key)).toBeUndefined()
    }
    expect(queryClient.getQueryCache().getAll()).toHaveLength(0)
  })
})

describe('WorkspacePage two-role single-business UI', () => {
  it('renders Bisnis Saya header, badges, tabs, and removes all legacy multi-workspace controls', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile')) return jsonRes({ data: makeProfile() })
      if (url.endsWith('/bff/isolation')) return jsonRes({ data: makeIsolation() })
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)

    expect(await screen.findByRole('heading', { name: 'Toko Sumber Rejeki' })).toBeInTheDocument()
    expect(screen.getByText('Terverifikasi')).toBeInTheDocument()
    expect(screen.getByTestId('business-version-badge')).toHaveTextContent('v2')
    expect(screen.getByTestId('tab-profile')).toBeInTheDocument()
    expect(screen.getByTestId('tab-branches')).toBeInTheDocument()
    expect(screen.getByTestId('tab-isolation')).toBeInTheDocument()

    expect(screen.queryByLabelText(/slug/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/ganti ruang kerja/i)).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: /undang|transfer|hapus anggota/i }),
    ).not.toBeInTheDocument()
    expect(screen.queryByText(/daftar anggota/i)).not.toBeInTheDocument()
    expect(screen.queryByRole('tab', { name: /anggota|tim/i })).not.toBeInTheDocument()
  })

  it('renders Dikarantina header badge when profile ownership_status is quarantined', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile')) {
        return jsonRes({ data: makeProfile({ ownership_status: 'quarantined' }) })
      }
      if (url.endsWith('/bff/isolation')) {
        return jsonRes({ data: makeIsolation({ ownership_status: 'quarantined' }) })
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)

    expect(await screen.findByRole('heading', { name: 'Toko Sumber Rejeki' })).toBeInTheDocument()
    expect(screen.getByText('Dikarantina')).toBeInTheDocument()
    expect(screen.queryByText('Terverifikasi')).not.toBeInTheDocument()
  })

  it('saves profile with exact payload and Idempotency-Key header', async () => {
    const user = userEvent.setup()
    let currentProfile = makeProfile()
    const profilePosts: Array<{ body: unknown; idempotencyKey: string | null }> = []

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/workspaces/current') && method === 'GET') {
        return jsonRes({ data: makeWorkspace({ name: currentProfile.business_name }) })
      }
      if (url.endsWith('/bff/profile') && method === 'GET') {
        return jsonRes({ data: currentProfile })
      }
      if (url.endsWith('/bff/isolation') && method === 'GET') {
        return jsonRes({ data: makeIsolation() })
      }
      if (url.endsWith('/bff/profile') && method === 'POST') {
        const headers = new Headers(init?.headers)
        const parsed = JSON.parse(String(init?.body ?? '{}'))
        profilePosts.push({ body: parsed, idempotencyKey: headers.get('idempotency-key') })
        currentProfile = makeProfile({
          business_name: parsed.business_name,
          details: {
            location: parsed.location,
            description: parsed.description,
            target_monthly_revenue: parsed.target_monthly_revenue,
          },
          version: currentProfile.version + 1,
        })
        return jsonRes({ data: currentProfile })
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)
    const nameInput = await screen.findByLabelText('Nama bisnis')
    const locationInput = screen.getByLabelText('Lokasi')
    const descInput = screen.getByLabelText('Deskripsi singkat')
    const revenueInput = screen.getByLabelText('Target omzet bulanan (IDR)')

    await user.clear(nameInput)
    await user.type(nameInput, 'Toko Berkah Baru')
    await user.clear(locationInput)
    await user.type(locationInput, 'Surabaya')
    await user.clear(descInput)
    await user.type(descInput, 'Grosir sembako terpercaya')
    await user.clear(revenueInput)
    await user.type(revenueInput, '90000000.25')
    await user.click(screen.getByRole('button', { name: 'Simpan profil bisnis' }))

    await waitFor(() => expect(profilePosts).toHaveLength(1))
    expect(profilePosts[0]?.idempotencyKey).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
    )
    expect(profilePosts[0]?.body).toEqual({
      expected_version: 2,
      business_name: 'Toko Berkah Baru',
      business_category: 'retail',
      location: 'Surabaya',
      description: 'Grosir sembako terpercaya',
      target_monthly_revenue: '90000000.25',
      currency: 'IDR',
      timezone: 'Asia/Jakarta',
      confirm: true,
    })
    expect(await screen.findByTestId('business-version-badge')).toHaveTextContent('v3')
  })

  it('reuses Idempotency-Key when retrying identical failed payload and rotates when changed', async () => {
    const user = userEvent.setup()
    const keys: Array<string | null> = []
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile') && method === 'GET') {
        return jsonRes({ data: makeProfile() })
      }
      if (url.endsWith('/bff/isolation')) return jsonRes({ data: makeIsolation() })
      if (url.endsWith('/bff/profile') && method === 'POST') {
        keys.push(new Headers(init?.headers).get('idempotency-key'))
        return jsonRes({ error: { code: 'UPSTREAM_UNAVAILABLE', message: 'Coba lagi nanti' } }, 503)
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)
    const nameInput = await screen.findByLabelText('Nama bisnis')
    const saveButton = screen.getByRole('button', { name: 'Simpan profil bisnis' })

    await user.click(saveButton)
    await waitFor(() => expect(keys).toHaveLength(1))

    await user.click(saveButton)
    await waitFor(() => expect(keys).toHaveLength(2))
    expect(keys[1]).toBe(keys[0])

    await user.clear(nameInput)
    await user.type(nameInput, 'Toko Berubah')
    await user.click(saveButton)
    await waitFor(() => expect(keys).toHaveLength(3))
    expect(keys[2]).not.toBe(keys[0])
  })

  it('handles 409 VERSION_CONFLICT with reload recovery button', async () => {
    const user = userEvent.setup()
    let latestVersion = 2
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/workspaces/current')) {
        return jsonRes({ data: makeWorkspace({ version: latestVersion }) })
      }
      if (url.endsWith('/bff/profile') && method === 'GET') {
        return jsonRes({ data: makeProfile({ version: latestVersion }) })
      }
      if (url.endsWith('/bff/isolation')) {
        return jsonRes({ data: makeIsolation() })
      }
      if (url.endsWith('/bff/profile') && method === 'POST') {
        latestVersion = 5
        return jsonRes(
          {
            error: {
              code: 'VERSION_CONFLICT',
              message: 'Profil berubah di sesi lain.',
            },
          },
          409,
        )
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)
    await screen.findByLabelText('Nama bisnis')
    await user.click(screen.getByRole('button', { name: 'Simpan profil bisnis' }))

    expect(await screen.findByText('Gagal menyimpan profil')).toBeInTheDocument()
    const reloadButton = screen.getByRole('button', { name: 'Muat ulang versi terbaru' })
    await user.click(reloadButton)

    expect(await screen.findByTestId('business-version-badge')).toHaveTextContent('v5')
  })

  it('renders Isolasi & Keamanan metrics, quarantine alert, and runs audit mutation', async () => {
    const user = userEvent.setup()
    const auditCalls: Array<{ body: unknown; idempotencyKey: string | null }> = []
    const quarantinedIsolation = makeIsolation({
      ownership_status: 'quarantined',
      rls_tables_active: 17,
      historical_orders_count: 42,
      historical_transactions_count: 88,
      conflicts: [
        {
          id: CONFLICT_ID,
          user_id: USER_ID,
          conflict_type: 'multi_business_owner',
          candidate_tenant_ids: [TENANT_ID],
          details: { count: 2 },
          status: 'quarantined',
          detected_at: '2026-12-30T00:00:00Z',
          resolved_at: null,
        },
      ],
    })

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile')) return jsonRes({ data: makeProfile() })
      if (url.endsWith('/bff/isolation') && method === 'GET') {
        return jsonRes({ data: quarantinedIsolation })
      }
      if (url.endsWith('/bff/isolation') && method === 'POST') {
        const headers = new Headers(init?.headers)
        auditCalls.push({
          body: JSON.parse(String(init?.body ?? '{}')),
          idempotencyKey: headers.get('idempotency-key'),
        })
        return jsonRes({ data: quarantinedIsolation })
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)
    await screen.findByRole('heading', { name: 'Toko Sumber Rejeki' })
    await user.click(screen.getByTestId('tab-isolation'))

    expect(await screen.findByTestId('isolation-ownership-status')).toHaveTextContent('Dikarantina')
    expect(screen.getByTestId('isolation-rls-count')).toHaveTextContent('17')
    expect(screen.getByTestId('isolation-orders-count')).toHaveTextContent('42')
    expect(screen.getByTestId('isolation-transactions-count')).toHaveTextContent('88')
    expect(screen.getByText('Konflik kepemilikan dikarantina')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Verifikasi isolasi' }))
    await waitFor(() => expect(auditCalls).toHaveLength(1))
    expect(auditCalls[0]?.body).toEqual({ dry_run: false })
    expect(auditCalls[0]?.idempotencyKey).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
    )
  })

  it('renders quarantine error alert when profile fetch fails with 403', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile')) {
        return jsonRes(
          {
            error: {
              code: 'FORBIDDEN',
              message: 'Business ownership is quarantined for this account',
            },
          },
          403,
        )
      }
      if (url.endsWith('/bff/isolation')) return jsonRes({ data: makeIsolation() })
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)

    expect(await screen.findByText('Akses bisnis tidak tersedia')).toBeInTheDocument()
    expect(
      screen.getByText(
        'Kepemilikan bisnis sedang dikarantina karena konflik data. Hubungi dukungan platform.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Coba lagi' })).toBeInTheDocument()
  })

  it('shows inline error when isolation audit fails and keeps edit branch errors inside modal', async () => {
    const user = userEvent.setup()

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile')) return jsonRes({ data: makeProfile() })
      if (url.endsWith('/bff/isolation') && method === 'GET') {
        return jsonRes({ data: makeIsolation() })
      }
      if (url.endsWith('/bff/isolation') && method === 'POST') {
        return jsonRes({ error: { code: 'INTERNAL_ERROR', message: 'Audit sementara gagal' } }, 500)
      }
      if (url.includes('/bff/workspaces/current/branches/') && method === 'PATCH') {
        return jsonRes({ error: { code: 'CONFLICT', message: 'Kode cabang sudah digunakan' } }, 409)
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)
    await screen.findByRole('heading', { name: 'Toko Sumber Rejeki' })

    await user.click(screen.getByTestId('tab-branches'))
    await user.click(screen.getByRole('button', { name: 'Ubah' }))
    await user.click(screen.getByRole('button', { name: 'Simpan cabang' }))
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent('Kode cabang sudah digunakan')
    await user.click(screen.getByRole('button', { name: 'Batal' }))

    await user.click(screen.getByTestId('tab-isolation'))
    await user.click(screen.getByRole('button', { name: 'Verifikasi isolasi' }))
    expect(await screen.findByText('Audit sementara gagal')).toBeInTheDocument()
  })

  it('renders error alert instead of false-green status when isolation fetch fails', async () => {
    const user = userEvent.setup()
    let failIsolation = true

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.endsWith('/bff/workspaces/current')) return jsonRes({ data: makeWorkspace() })
      if (url.endsWith('/bff/profile')) return jsonRes({ data: makeProfile() })
      if (url.endsWith('/bff/isolation')) {
        if (failIsolation) {
          return jsonRes(
            {
              error: {
                code: 'INTERNAL_ERROR',
                message: 'Layanan isolasi tidak tersedia',
              },
            },
            500,
          )
        }
        return jsonRes({ data: makeIsolation() })
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<WorkspacePage />)
    await screen.findByRole('heading', { name: 'Toko Sumber Rejeki' })
    expect(screen.getByText('Terkonfirmasi')).toBeInTheDocument()
    expect(screen.queryByText('CONFIRMED')).not.toBeInTheDocument()

    await user.click(screen.getByTestId('tab-isolation'))

    expect(await screen.findByText('Gagal memuat status isolasi')).toBeInTheDocument()
    expect(screen.getByText('Layanan isolasi tidak tersedia')).toBeInTheDocument()
    expect(screen.queryByText('Tidak ada konflik kepemilikan')).not.toBeInTheDocument()
    expect(screen.queryByText('Belum diprovisioning')).not.toBeInTheDocument()

    failIsolation = false
    await user.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(await screen.findByText('Tidak ada konflik kepemilikan')).toBeInTheDocument()
    expect(screen.getByTestId('isolation-ownership-status')).toHaveTextContent('Terverifikasi')
  })
})
