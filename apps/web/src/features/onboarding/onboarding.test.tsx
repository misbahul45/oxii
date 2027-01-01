import '@testing-library/jest-dom/vitest'
import type { ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const cookiesMock = vi.hoisted(() => vi.fn())
const routerMock = vi.hoisted(() => ({
  refresh: vi.fn(),
  push: vi.fn(),
  replace: vi.fn(),
}))
const toastMock = vi.hoisted(() => ({ success: vi.fn(), error: vi.fn() }))

vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))
vi.mock('next/navigation', () => ({
  usePathname: () => '/onboarding',
  useRouter: () => routerMock,
}))
vi.mock('sonner', () => ({ toast: toastMock }))

import { POST as postConfirmationRoute } from '@/app/bff/onboarding/requests/route'
import {
  GET as getProfileRoute,
  POST as postProfileRoute,
} from '@/app/bff/onboarding/profile/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'
import type { BusinessProfile } from '@/features/workspace/schemas/workspace.schema'

import { OnboardingPage } from './components/onboarding-page'
import { OnboardingProfilePage } from './components/onboarding-profile-page'
import {
  onboardingConfirmationBodySchema,
  onboardingDataSchema,
  onboardingProfileBodySchema,
  type OnboardingData,
} from './schemas/onboarding.schema'

const BACKEND_TOKEN = 'backend-secret-token-onb-0123456789'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const REQUEST_ID = 'req-onb-valid-12345678'

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

function makeProfile(overrides: Partial<BusinessProfile> = {}): BusinessProfile {
  return {
    business_id: TENANT_ID,
    owner_user_id: USER_ID,
    business_name: 'Toko Awal',
    business_category: 'retail',
    details: {
      location: 'Jakarta',
      description: null,
      target_monthly_revenue: '50000000',
    },
    onboarding_status: 'IN_PROGRESS',
    status: 'ACTIVE',
    ownership_status: 'verified',
    currency: 'IDR',
    timezone: 'Asia/Jakarta',
    version: 1,
    created_at: '2026-12-01T00:00:00Z',
    updated_at: '2026-12-10T00:00:00Z',
    ...overrides,
  }
}

function makeOnboarding(overrides: Partial<OnboardingData> = {}): OnboardingData {
  return {
    status: 'draft',
    profile: makeProfile(),
    ...overrides,
  }
}

async function signedSessionCookie(): Promise<string> {
  return signSessionToken(
    createSessionPayload({
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'owner@oxii.local', role: 'USER' },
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

function getReq(path: string): Request {
  return new Request(`http://localhost:3000${path}`, {
    headers: { 'x-request-id': REQUEST_ID },
  })
}

function jsonRes(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'x-request-id': REQUEST_ID },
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
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.clearAllMocks()
  cookiesMock.mockReset()
})

describe('onboarding schemas', () => {
  it('validates required manual fields and confirmation fields strictly', () => {
    expect(
      onboardingProfileBodySchema.parse({
        expected_version: 1,
        business_name: '  Toko Maju  ',
        business_category: ' retail ',
        location: ' Bandung ',
        target_monthly_revenue: ' 75000000.50 ',
      }),
    ).toEqual({
      expected_version: 1,
      business_name: 'Toko Maju',
      business_category: 'retail',
      location: 'Bandung',
      target_monthly_revenue: '75000000.50',
    })
    expect(
      onboardingConfirmationBodySchema.parse({
        expected_version: 2,
        business_category: 'services',
        target_monthly_revenue: '100000000',
      }),
    ).toEqual({
      expected_version: 2,
      business_category: 'services',
      target_monthly_revenue: '100000000',
    })

    for (const payload of [
      {
        expected_version: 1,
        business_name: 'Toko Maju',
        business_category: 'retail',
        location: ' ',
        target_monthly_revenue: '50000000',
      },
      {
        expected_version: 1,
        business_name: 'Toko Maju',
        business_category: 'retail',
        location: 'Bandung',
        target_monthly_revenue: '-1',
      },
      {
        expected_version: 1,
        business_name: 'Toko Maju',
        business_category: 'retail',
        location: 'Bandung',
        target_monthly_revenue: '50000000',
        owner_user_id: USER_ID,
      },
    ]) {
      expect(onboardingProfileBodySchema.safeParse(payload).success).toBe(false)
    }
    expect(
      onboardingConfirmationBodySchema.safeParse({
        expected_version: 1,
        business_category: 'retail',
        target_monthly_revenue: '1e5',
      }).success,
    ).toBe(false)
  })

  it('parses the authoritative onboarding readback envelope data', () => {
    expect(onboardingDataSchema.parse(makeOnboarding())).toEqual(makeOnboarding())
    expect(
      onboardingDataSchema.safeParse({ status: 'confirmed', profile: { version: 1 } }).success,
    ).toBe(false)
  })
})

describe('onboarding BFF routes', () => {
  it('rejects unauthenticated reads and invalid mutations before upstream fetch', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    await authenticatedStore(false)

    const unauthenticated = await getProfileRoute(getReq('/bff/onboarding/profile'))
    expect(unauthenticated.status).toBe(401)
    expect(unauthenticated.headers.get('cache-control')).toContain('no-store')

    await authenticatedStore(true)
    const invalid = await postProfileRoute(
      postReq('/bff/onboarding/profile', {
        expected_version: 1,
        business_name: 'Toko Maju',
        business_category: 'retail',
        location: ' ',
        target_monthly_revenue: '50000000',
      }),
    )
    expect(invalid.status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('forwards authenticated profile reads with request ID and no-store', async () => {
    await authenticatedStore(true)
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonRes({ data: makeOnboarding(), request_id: REQUEST_ID }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const response = await getProfileRoute(getReq('/bff/onboarding/profile'))

    expect(response.status).toBe(200)
    expect(response.headers.get('cache-control')).toContain('no-store')
    const call = fetchMock.mock.calls[0]
    if (!call) throw new Error('Expected upstream fetch')
    expect(String(call[0])).toMatch(/\/api\/v1\/onboarding\/profile$/)
    const headers = new Headers(call[1]?.headers)
    expect(headers.get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
    expect(headers.get('x-request-id')).toBe(REQUEST_ID)
  })

  it('forwards both mutations with validated bodies and idempotency keys', async () => {
    await authenticatedStore(true)
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonRes({ data: makeOnboarding(), request_id: REQUEST_ID }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const manualBody = {
      expected_version: 1,
      business_name: 'Toko Maju',
      business_category: 'retail',
      location: 'Bandung',
      target_monthly_revenue: '75000000',
    }
    const confirmationBody = {
      expected_version: 1,
      business_category: 'retail',
      target_monthly_revenue: '75000000',
    }

    const manualResponse = await postProfileRoute(postReq('/bff/onboarding/profile', manualBody))
    const confirmationResponse = await postConfirmationRoute(
      postReq('/bff/onboarding/requests', confirmationBody),
    )

    expect(manualResponse.status).toBe(200)
    expect(confirmationResponse.status).toBe(200)
    expect(fetchMock).toHaveBeenCalledTimes(2)
    const manualCall = fetchMock.mock.calls[0]
    const confirmationCall = fetchMock.mock.calls[1]
    if (!manualCall || !confirmationCall) throw new Error('Expected upstream mutations')
    expect(String(manualCall[0])).toMatch(/\/api\/v1\/onboarding\/profile$/)
    expect(String(confirmationCall[0])).toMatch(/\/api\/v1\/onboarding\/requests$/)
    expect(JSON.parse(String(manualCall[1]?.body))).toEqual(manualBody)
    expect(JSON.parse(String(confirmationCall[1]?.body))).toEqual(confirmationBody)
    for (const call of [manualCall, confirmationCall]) {
      const headers = new Headers(call[1]?.headers)
      expect(headers.get('authorization')).toBe(`Bearer ${BACKEND_TOKEN}`)
      expect(headers.get('idempotency-key')).toBe(IDEMPOTENCY_KEY)
      expect(headers.get('x-request-id')).toBe(REQUEST_ID)
    }
  })

  it('rejects cross-site mutations', async () => {
    await authenticatedStore(true)
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    const response = await postConfirmationRoute(
      postReq(
        '/bff/onboarding/requests',
        {
          expected_version: 1,
          business_category: 'retail',
          target_monthly_revenue: '50000000',
        },
        { origin: 'https://evil.example' },
      ),
    )

    expect(response.status).toBe(403)
    expect(fetchMock).not.toHaveBeenCalled()
  })
})

describe('onboarding pages', () => {
  it('saves a manual draft with the exact payload and renders the readback', async () => {
    const user = userEvent.setup()
    let current = makeOnboarding()
    const posts: Array<{ body: unknown; key: string | null }> = []
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/onboarding/profile') && method === 'GET') {
        return jsonRes({ data: current })
      }
      if (url.endsWith('/bff/onboarding/profile') && method === 'POST') {
        const body = JSON.parse(String(init?.body ?? '{}'))
        posts.push({ body, key: new Headers(init?.headers).get('idempotency-key') })
        current = makeOnboarding({
          status: 'draft',
          profile: makeProfile({
            business_name: body.business_name,
            business_category: body.business_category,
            details: {
              location: body.location,
              description: null,
              target_monthly_revenue: body.target_monthly_revenue,
            },
            version: 2,
          }),
        })
        return jsonRes({ data: current })
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<OnboardingProfilePage />)
    const nameInput = await screen.findByLabelText('Nama bisnis')
    const locationInput = screen.getByLabelText('Lokasi')
    const revenueInput = screen.getByLabelText('Target omzet bulanan (IDR)')
    await user.clear(nameInput)
    await user.type(nameInput, 'Toko Maju')
    await user.clear(locationInput)
    await user.type(locationInput, 'Bandung')
    await user.clear(revenueInput)
    await user.type(revenueInput, '75000000.50')
    await user.click(screen.getByRole('button', { name: 'Simpan draf profil' }))

    await waitFor(() => expect(posts).toHaveLength(1))
    expect(posts[0]?.body).toEqual({
      expected_version: 1,
      business_name: 'Toko Maju',
      business_category: 'retail',
      location: 'Bandung',
      target_monthly_revenue: '75000000.50',
    })
    expect(posts[0]?.key).toMatch(/^[0-9a-f-]{36}$/)
    expect(await screen.findByText('Draf profil tersimpan')).toBeInTheDocument()
    expect(screen.getByTestId('onboarding-version')).toHaveTextContent('v2')
    expect(screen.getByTestId('onboarding-status')).toHaveTextContent('Draf')
  })

  it('confirms category and revenue and renders confirmed readback', async () => {
    const user = userEvent.setup()
    let current = makeOnboarding()
    const posts: Array<{ body: unknown; key: string | null }> = []
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/onboarding/profile') && method === 'GET') {
        return jsonRes({ data: current })
      }
      if (url.endsWith('/bff/onboarding/requests') && method === 'POST') {
        const body = JSON.parse(String(init?.body ?? '{}'))
        posts.push({ body, key: new Headers(init?.headers).get('idempotency-key') })
        current = makeOnboarding({
          status: 'confirmed',
          profile: makeProfile({
            business_category: body.business_category,
            details: {
              location: 'Jakarta',
              description: null,
              target_monthly_revenue: body.target_monthly_revenue,
            },
            onboarding_status: 'CONFIRMED',
            version: 2,
          }),
        })
        return jsonRes({ data: current })
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<OnboardingPage />)
    const revenueInput = await screen.findByLabelText('Target omzet bulanan (IDR)')
    await user.clear(revenueInput)
    await user.type(revenueInput, '100000000')
    await user.click(screen.getByRole('button', { name: 'Konfirmasi bisnis' }))

    await waitFor(() => expect(posts).toHaveLength(1))
    expect(posts[0]?.body).toEqual({
      expected_version: 1,
      business_category: 'retail',
      target_monthly_revenue: '100000000',
    })
    expect(await screen.findByText('Bisnis terkonfirmasi')).toBeInTheDocument()
    expect(screen.getByTestId('onboarding-version')).toHaveTextContent('v2')
    expect(screen.getByTestId('onboarding-status')).toHaveTextContent('Terkonfirmasi')
  })

  it('keeps invalid manual input client-side and reuses keys only for identical retries', async () => {
    const user = userEvent.setup()
    const keys: Array<string | null> = []
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/onboarding/profile') && method === 'GET') {
        return jsonRes({ data: makeOnboarding() })
      }
      if (url.endsWith('/bff/onboarding/requests') && method === 'POST') {
        keys.push(new Headers(init?.headers).get('idempotency-key'))
        return jsonRes({ error: { code: 'UPSTREAM_UNAVAILABLE', message: 'Coba lagi' } }, 503)
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    const manual = renderWithQuery(<OnboardingProfilePage />)
    const locationInput = await screen.findByLabelText('Lokasi')
    await user.clear(locationInput)
    await user.click(screen.getByRole('button', { name: 'Simpan draf profil' }))
    expect(await screen.findByText('Lokasi wajib diisi.')).toBeInTheDocument()
    expect(keys).toHaveLength(0)
    manual.unmount()

    renderWithQuery(<OnboardingPage />)
    const confirmButton = await screen.findByRole('button', { name: 'Konfirmasi bisnis' })
    await user.click(confirmButton)
    await waitFor(() => expect(keys).toHaveLength(1))
    await user.click(confirmButton)
    await waitFor(() => expect(keys).toHaveLength(2))
    expect(keys[1]).toBe(keys[0])

    const revenueInput = screen.getByLabelText('Target omzet bulanan (IDR)')
    await user.clear(revenueInput)
    await user.type(revenueInput, '90000000')
    await user.click(confirmButton)
    await waitFor(() => expect(keys).toHaveLength(3))
    expect(keys[2]).not.toBe(keys[0])
  })

  it('offers an authoritative reload after a version conflict', async () => {
    const user = userEvent.setup()
    let version = 1
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'
      if (url.endsWith('/bff/onboarding/profile') && method === 'GET') {
        return jsonRes({
          data: makeOnboarding({ profile: makeProfile({ version }) }),
        })
      }
      if (url.endsWith('/bff/onboarding/requests') && method === 'POST') {
        version = 4
        return jsonRes(
          { error: { code: 'VERSION_CONFLICT', message: 'Profil sudah berubah' } },
          409,
        )
      }
      return jsonRes({ error: { code: 'NOT_FOUND', message: 'Not found' } }, 404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQuery(<OnboardingPage />)
    await screen.findByRole('button', { name: 'Konfirmasi bisnis' })
    await user.click(screen.getByRole('button', { name: 'Konfirmasi bisnis' }))
    const reload = await screen.findByRole('button', { name: 'Muat ulang versi terbaru' })
    await user.click(reload)

    await waitFor(() => expect(screen.getByTestId('onboarding-version')).toHaveTextContent('v4'))
  })
})
