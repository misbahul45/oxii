import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { session, backend } = vi.hoisted(() => ({
  session: vi.fn(),
  backend: vi.fn(),
}))

vi.mock('server-only', () => ({}))
vi.mock('@/lib/auth/session', () => ({ getSession: session }))
vi.mock('@/lib/api/backend', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api/backend')>()),
  backendFetch: backend,
}))

import { POST as startTrial } from './route'
import { GET as getCurrent } from './current/route'

const ORIGIN = 'http://localhost:3000'
const REQUEST_ID = 'req-subscription-123'
const UPSTREAM_REQUEST_ID = 'req-upstream-123'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const BACKEND_TOKEN = 'test-backend-token'

const subscription = {
  subscription_id: '41000000-0000-4000-8000-000000000004',
  status: 'TRIALING',
  plan_id: '30000000-0000-4000-8000-000000000003',
  plan_version: 1,
  version: 1,
  period_start: '2026-01-01T00:00:00Z',
  period_end: '2026-01-15T00:00:00Z',
  reason: 'Trial started',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const current = {
  subscription,
  plan: {
    plan_id: subscription.plan_id,
    code: 'TRIAL',
    name: 'Uji Coba',
    description: 'Paket masa uji gratis.',
    price: { amount: '0', currency: 'IDR' },
    billing_interval: 'MONTHLY',
    trial_duration_days: 14,
    status: 'ACTIVE',
    effective_at: '2026-01-01T00:00:00Z',
    entitlements: [],
  },
  quota: [],
  scheduled: null,
}

const trialResult = { subscription, scheduled: null }

function getRequest() {
  return new Request(`${ORIGIN}/bff/subscriptions/current`, {
    headers: { 'x-request-id': REQUEST_ID },
  })
}

function postRequest() {
  return new Request(`${ORIGIN}/bff/subscriptions`, {
    method: 'POST',
    headers: {
      origin: ORIGIN,
      'content-type': 'application/json',
      'idempotency-key': IDEMPOTENCY_KEY,
      'x-request-id': REQUEST_ID,
    },
    body: JSON.stringify({}),
  })
}

beforeEach(() => {
  session.mockResolvedValue({ token: BACKEND_TOKEN })
})

afterEach(() => {
  vi.resetAllMocks()
})

describe('subscription BFF routes', () => {
  it('forwards the current request with the session and request ID', async () => {
    backend.mockResolvedValue({
      data: current,
      status: 200,
      requestId: UPSTREAM_REQUEST_ID,
    })

    const response = await getCurrent(getRequest())

    expect(response.status).toBe(200)
    expect(response.headers.get('cache-control')).toContain('no-store')
    expect(backend).toHaveBeenCalledWith('/api/v1/subscriptions/current', {
      backendToken: BACKEND_TOKEN,
      headers: { 'x-request-id': REQUEST_ID },
    })
    expect(await response.json()).toEqual({
      data: current,
      request_id: UPSTREAM_REQUEST_ID,
    })
  })

  it('rejects unknown fields in the current subscription response', async () => {
    backend.mockResolvedValue({
      data: {
        ...current,
        subscription: { ...subscription, token: 'must-not-leak' },
      },
      status: 200,
      requestId: UPSTREAM_REQUEST_ID,
    })

    const response = await getCurrent(getRequest())
    const payload = await response.json()

    expect(response.status).toBe(502)
    expect(payload.error.code).toBe('UPSTREAM_INVALID_RESPONSE')
    expect(JSON.stringify(payload)).not.toContain('must-not-leak')
  })

  it('forwards the trial body and idempotency key', async () => {
    backend.mockResolvedValue({
      data: trialResult,
      status: 200,
      requestId: UPSTREAM_REQUEST_ID,
    })

    const response = await startTrial(postRequest())

    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith('/api/v1/subscriptions', {
      method: 'POST',
      body: {},
      backendToken: BACKEND_TOKEN,
      headers: {
        'Idempotency-Key': IDEMPOTENCY_KEY,
        'x-request-id': REQUEST_ID,
      },
    })
    expect(await response.json()).toEqual({
      data: trialResult,
      request_id: UPSTREAM_REQUEST_ID,
    })
  })

  it('rejects unknown fields in the trial response', async () => {
    backend.mockResolvedValue({
      data: { ...trialResult, debug: { token: 'must-not-leak' } },
      status: 200,
      requestId: UPSTREAM_REQUEST_ID,
    })

    const response = await startTrial(postRequest())
    const payload = await response.json()

    expect(response.status).toBe(502)
    expect(payload.error.code).toBe('UPSTREAM_INVALID_RESPONSE')
    expect(JSON.stringify(payload)).not.toContain('must-not-leak')
  })
})
