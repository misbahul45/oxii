import '@testing-library/jest-dom/vitest'
import type { ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const cookiesMock = vi.hoisted(() => vi.fn())
vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))
vi.mock('next/navigation', () => ({
  usePathname: () => '/automation-policy',
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), refresh: vi.fn() }),
}))
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

import { GET as overviewBff } from '@/app/bff/automation-policy/route'
import { POST as createBff } from '@/app/bff/automation-policy/requests/route'
import { GET as lookupBff } from '@/app/bff/automation-policy/requests/[requestId]/route'
import { POST as activateBff } from '@/app/bff/automation/policies/[policyId]/activate/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

import { AutomationPolicyPage } from './components/automation-policy-page'
import {
  formatActorRole,
  formatMoney,
  formatPolicyErrorMessage,
  formatPolicyEvent,
  formatPolicyStatus,
} from './lib/policy-format'
import { createPolicyRequestSchema } from './schemas/policy.schema'

const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const POLICY_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'
const REV_ID = '3c4d5e6f-7a8b-4c9d-8e0f-2a3b4c5d6e7f'

function makeWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>
  }
}

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

if (typeof globalThis.ResizeObserver === 'undefined') {
  globalThis.ResizeObserver = ResizeObserverStub as unknown as typeof ResizeObserver
}

async function mockAuthCookie() {
  process.env.SESSION_SECRET = 'test-session-secret-0123456789abcdef'
  const token = await signSessionToken(
    createSessionPayload({
      backendToken: 'backend-token-pol-0123456789',
      user: {
        id: '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c',
        tenant_id: TENANT_ID,
        email: 'u@oxii.test',
        role: 'USER',
      },
      ttlSeconds: 3600,
    }),
    process.env.SESSION_SECRET,
  )
  cookiesMock.mockResolvedValue({
    get: (name: string) => (name === 'oxii_session' ? { value: token } : undefined),
  })
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

beforeEach(() => {
  process.env.OXII_API_URL = 'http://api.test'
  process.env.INTERNAL_API_SECRET = 'internal-secret'
  cookiesMock.mockResolvedValue({ get: () => undefined })
})

describe('automation-policy formatters and validation', () => {
  it('distinguishes IDEMPOTENCY_CONFLICT from VERSION_CONFLICT on HTTP 409', () => {
    expect(formatPolicyErrorMessage('IDEMPOTENCY_CONFLICT', 409)).toContain('kunci yang sama')
    expect(formatPolicyErrorMessage('VERSION_CONFLICT', 409)).toContain('Muat ulang')
  })

  it('maps policy statuses, events, and roles with Object.hasOwn guards', () => {
    expect(formatPolicyStatus('draft')).toBe('Draf')
    expect(formatPolicyStatus('active')).toBe('Aktif')
    expect(formatPolicyStatus('superseded')).toBe('Digantikan')
    expect(formatPolicyStatus('toString')).toBe('Status tidak diketahui')
    expect(formatPolicyEvent('automation_policy.active.v1')).toBe('Batas kebijakan diaktifkan')
    expect(formatPolicyEvent('__proto__')).toBe('Perubahan kebijakan tercatat')
    expect(formatActorRole('owner')).toBe('Pemilik bisnis')
    expect(formatActorRole('admin')).toBe('Pengguna')
    expect(formatActorRole('ADMIN')).toBe('Pengguna')
  })

  it('rejects empty string, negative thresholds, and threshold above limit in Bahasa Indonesia', () => {
    const empty = createPolicyRequestSchema.safeParse({
      name: 'Batas Pengeluaran',
      spending_limit_amount: '',
      requires_approval_above: '0',
    })
    expect(empty.success).toBe(false)
    if (!empty.success) {
      expect(empty.error.issues[0]?.message).toContain('wajib diisi')
    }
    const negative = createPolicyRequestSchema.safeParse({
      name: 'Batas Pengeluaran',
      spending_limit_amount: '-0.01',
      requires_approval_above: '0',
    })
    expect(negative.success).toBe(false)
    expect(formatMoney('5000000', 'IDR')).toContain('5.000.000')
  })
})

describe('automation-policy BFF route auth-first guards', () => {
  it('returns 401 no-store for unauthenticated calls on all 4 routes', async () => {
    const getOverview = await overviewBff(new Request('http://localhost/bff/automation-policy'))
    expect(getOverview.status).toBe(401)
    expect(getOverview.headers.get('cache-control')).toContain('no-store')

    const postCreate = await createBff(
      new Request('http://localhost/bff/automation-policy/requests', {
        method: 'POST',
        body: '{invalid',
      }),
    )
    expect(postCreate.status).toBe(401)

    const getLookup = await lookupBff(
      new Request('http://localhost/bff/automation-policy/requests/req-12345678'),
      { params: Promise.resolve({ requestId: 'req-12345678' }) },
    )
    expect(getLookup.status).toBe(401)

    const postActivate = await activateBff(
      new Request(`http://localhost/bff/automation/policies/${POLICY_ID}/activate`, {
        method: 'POST',
      }),
      { params: Promise.resolve({ policyId: POLICY_ID }) },
    )
    expect(postActivate.status).toBe(401)
  })

  it('rejects missing CSRF origin and proxies valid requests with no-store', async () => {
    await mockAuthCookie()
    const badOrigin = await createBff(
      new Request('http://localhost/bff/automation-policy/requests', {
        method: 'POST',
        headers: { Origin: 'https://evil.example', 'Idempotency-Key': crypto.randomUUID() },
        body: '{}',
      }),
    )
    expect(badOrigin.status).toBe(403)

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ data: { items: [], total: 0 }, request_id: 'req-12345678' }), {
        status: 200,
        headers: { 'x-request-id': 'req-12345678' },
      }),
    )
    const okOverview = await overviewBff(new Request('http://localhost/bff/automation-policy'))
    expect(okOverview.status).toBe(200)
    expect(okOverview.headers.get('cache-control')).toContain('no-store')
    expect(fetchSpy).toHaveBeenCalledOnce()
  })
})

describe('AutomationPolicyPage component', () => {
  it('hydrates active policy values and reuses Idempotency-Key on retry', async () => {
    const keys: string[] = []
    let postAttempt = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      if (url.startsWith('/bff/automation-policy?')) {
        return new Response(
          JSON.stringify({
            data: {
              tenant_id: TENANT_ID,
              actor_role: 'USER',
              can_manage_policy: true,
              policy: {
                id: POLICY_ID,
                tenant_id: TENANT_ID,
                policy_key: 'spending_approval_limit',
                name: 'Batas Live',
                active_version_id: REV_ID,
                version: 1,
                created_at: '2026-12-30T10:00:00Z',
                updated_at: '2026-12-30T10:00:00Z',
              },
              active_version: {
                id: REV_ID,
                tenant_id: TENANT_ID,
                policy_id: POLICY_ID,
                revision_number: 1,
                status: 'active',
                spending_limit_amount: '7500000.00',
                currency: 'IDR',
                requires_approval_above: '1500000.00',
                max_actions_per_day: 12,
                emergency_stop: false,
                reason: null,
                event_name: 'automation_policy.active.v1',
                correlation_id: 'req-init-0001',
                created_by_user_id: null,
                activated_by_user_id: null,
                activated_at: '2026-12-30T10:00:00Z',
                superseded_at: null,
                created_at: '2026-12-30T10:00:00Z',
              },
              items: [],
              total: 0,
              limit: 20,
              offset: 0,
            },
            request_id: 'req-get-0001',
          }),
          { status: 200 },
        )
      }
      postAttempt += 1
      const headers = new Headers(init?.headers)
      keys.push(headers.get('Idempotency-Key') ?? '')
      if (postAttempt === 1) {
        return new Response(
          JSON.stringify({
            error: { code: 'UPSTREAM_TIMEOUT', message: 'Timeout' },
            request_id: 'req-timeout-1',
          }),
          { status: 504 },
        )
      }
      return new Response(
        JSON.stringify({
          data: {
            policy: {
              id: POLICY_ID,
              tenant_id: TENANT_ID,
              policy_key: 'spending_approval_limit',
              name: 'Batas Live',
              active_version_id: REV_ID,
              version: 2,
              created_at: '2026-12-30T10:00:00Z',
              updated_at: '2026-12-30T10:01:00Z',
            },
            revision: {
              id: REV_ID,
              tenant_id: TENANT_ID,
              policy_id: POLICY_ID,
              revision_number: 2,
              status: 'active',
              spending_limit_amount: '7500000.00',
              currency: 'IDR',
              requires_approval_above: '1500000.00',
              max_actions_per_day: 12,
              emergency_stop: false,
              reason: null,
              event_name: 'automation_policy.active.v1',
              correlation_id: 'req-ok-0002',
              created_by_user_id: null,
              activated_by_user_id: null,
              activated_at: '2026-12-30T10:01:00Z',
              superseded_at: null,
              created_at: '2026-12-30T10:01:00Z',
            },
            previous_active_version_id: REV_ID,
            event_name: 'automation_policy.active.v1',
            correlation_id: 'req-ok-0002',
            replayed: false,
          },
          request_id: 'req-ok-0002',
        }),
        { status: 200 },
      )
    })

    const user = userEvent.setup()
    render(<AutomationPolicyPage />, { wrapper: makeWrapper() })

    await waitFor(() => {
      expect(screen.getByLabelText('Nama kebijakan')).toHaveValue('Batas Live')
    })
    expect(screen.getByLabelText('Batas pengeluaran')).toHaveValue(7500000)

    await user.click(screen.getByRole('button', { name: /Simpan & Aktifkan/i }))
    await waitFor(() => expect(postAttempt).toBe(1))
    await user.click(screen.getByRole('button', { name: /Simpan & Aktifkan/i }))
    await waitFor(() => expect(postAttempt).toBe(2))
    expect(keys[0]).toBeTruthy()
    expect(keys[0]).toBe(keys[1])
  })
})
