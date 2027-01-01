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

import { GET as getQuota } from './quota/route'
import { POST as postLimits } from './limits/route'
import { GET as getInvoices, POST as postCheckout } from './invoices/route'
import { GET as getInvoiceDetail } from './invoices/[invoiceId]/route'
import { GET as getPayments } from './payments/route'

const ORIGIN = 'http://localhost:3000'
const REQUEST_ID = 'req-billing-123'
const UPSTREAM_REQUEST_ID = 'req-upstream-456'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const BACKEND_TOKEN = 'test-backend-token'

const quota = {
  subscription: null,
  plan: null,
  quota: [],
  scheduled: null,
  calculated_at: '2026-01-01T00:00:00Z',
}

const decision = {
  decision: 'REJECTED',
  reason: 'QUOTA_EXHAUSTED',
  quota: {
    metric_code: 'AI_REQUEST',
    used: 50,
    limit: 50,
    remaining: 0,
    window_start: '2026-01-01T00:00:00Z',
    window_end: '2026-02-01T00:00:00Z',
  },
  plans: [],
}

const invoice = {
  invoice_id: '51000000-0000-4000-8000-000000000001',
  subscription_id: '41000000-0000-4000-8000-000000000004',
  provider: 'sandbox',
  provider_invoice_id: 'sandbox-abc123',
  amount: '100000',
  currency: 'IDR',
  status: 'OPEN',
  plan_id: '30000000-0000-4000-8000-000000000002',
  plan_version: 1,
  period_start: '2026-01-01T00:00:00Z',
  period_end: '2026-02-01T00:00:00Z',
  issued_at: '2026-01-01T00:00:00Z',
  paid_at: null,
}

function getRequest(path: string) {
  return new Request(`${ORIGIN}${path}`, { headers: { 'x-request-id': REQUEST_ID } })
}

function postRequest(path: string, body: unknown) {
  return new Request(`${ORIGIN}${path}`, {
    method: 'POST',
    headers: {
      origin: ORIGIN,
      'content-type': 'application/json',
      'idempotency-key': IDEMPOTENCY_KEY,
      'x-request-id': REQUEST_ID,
    },
    body: JSON.stringify(body),
  })
}

beforeEach(() => {
  session.mockResolvedValue({ token: BACKEND_TOKEN })
})

afterEach(() => {
  vi.resetAllMocks()
})

describe('billing BFF routes', () => {
  it('requires a session', async () => {
    session.mockResolvedValue(null)
    const response = await getQuota(getRequest('/bff/billing/quota'))
    expect(response.status).toBe(401)
    expect(backend).not.toHaveBeenCalled()
  })

  it('forwards the quota request with the session token and request ID', async () => {
    backend.mockResolvedValue({ data: quota, status: 200, requestId: UPSTREAM_REQUEST_ID })
    const response = await getQuota(getRequest('/bff/billing/quota'))
    expect(response.status).toBe(200)
    expect(response.headers.get('cache-control')).toContain('no-store')
    expect(backend).toHaveBeenCalledWith('/api/v1/billing/quota', {
      backendToken: BACKEND_TOKEN,
      headers: { 'x-request-id': REQUEST_ID },
    })
    expect(await response.json()).toEqual({ data: quota, request_id: UPSTREAM_REQUEST_ID })
  })

  it('forwards the limits decision with the idempotency key', async () => {
    backend.mockResolvedValue({ data: decision, status: 200, requestId: UPSTREAM_REQUEST_ID })
    const response = await postLimits(
      postRequest('/bff/billing/limits', { metric_code: 'AI_REQUEST', quantity: 10 }),
    )
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith('/api/v1/billing/limits', {
      method: 'POST',
      body: { metric_code: 'AI_REQUEST', quantity: 10 },
      backendToken: BACKEND_TOKEN,
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY, 'x-request-id': REQUEST_ID },
    })
    expect((await response.json()).data.decision).toBe('REJECTED')
  })

  it('rejects a limits body with unknown fields before calling upstream', async () => {
    const response = await postLimits(
      postRequest('/bff/billing/limits', { quantity: 1, status: 'ACTIVE' }),
    )
    expect(response.status).toBe(400)
    expect(backend).not.toHaveBeenCalled()
  })

  it('rejects cross-site mutations', async () => {
    const request = new Request(`${ORIGIN}/bff/billing/limits`, {
      method: 'POST',
      headers: {
        origin: 'https://evil.example',
        'content-type': 'application/json',
        'idempotency-key': IDEMPOTENCY_KEY,
        'x-request-id': REQUEST_ID,
      },
      body: JSON.stringify({ metric_code: 'AI_REQUEST', quantity: 1 }),
    })
    const response = await postLimits(request)
    expect(response.status).toBe(403)
    expect((await response.json()).error.code).toBe('CSRF_REJECTED')
    expect(backend).not.toHaveBeenCalled()
  })

  it('lists invoices and rejects upstream payloads with unknown fields', async () => {
    backend.mockResolvedValue({ data: { items: [invoice] }, status: 200, requestId: null })
    const response = await getInvoices(getRequest('/bff/billing/invoices'))
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith('/api/v1/payments/invoices', {
      backendToken: BACKEND_TOKEN,
      headers: { 'x-request-id': REQUEST_ID },
    })
    expect((await response.json()).data.items).toHaveLength(1)

    backend.mockResolvedValue({
      data: { items: [{ ...invoice, token: 'must-not-leak' }] },
      status: 200,
      requestId: null,
    })
    const leaked = await getInvoices(getRequest('/bff/billing/invoices'))
    expect(leaked.status).toBe(502)
    expect(JSON.stringify(await leaked.json())).not.toContain('must-not-leak')
  })

  it('forwards checkout with the idempotency key', async () => {
    const checkoutResult = {
      invoice,
      checkout: { provider: 'sandbox', provider_invoice_id: 'sandbox-abc123', status: 'PENDING' },
    }
    backend.mockResolvedValue({ data: checkoutResult, status: 200, requestId: null })
    const response = await postCheckout(
      postRequest('/bff/billing/invoices', { subscription_id: invoice.subscription_id }),
    )
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith('/api/v1/payments/checkout', {
      method: 'POST',
      body: { subscription_id: invoice.subscription_id },
      backendToken: BACKEND_TOKEN,
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY, 'x-request-id': REQUEST_ID },
    })
    expect((await response.json()).data.checkout.status).toBe('PENDING')
  })

  it('rejects an invalid invoice id without calling upstream', async () => {
    const response = await getInvoiceDetail(getRequest('/bff/billing/invoices/nope'), {
      params: Promise.resolve({ invoiceId: 'nope' }),
    })
    expect(response.status).toBe(400)
    expect(backend).not.toHaveBeenCalled()
  })

  it('forwards the invoice detail for a valid id', async () => {
    const detail = { ...invoice, payments: [] }
    backend.mockResolvedValue({ data: detail, status: 200, requestId: null })
    const response = await getInvoiceDetail(
      getRequest(`/bff/billing/invoices/${invoice.invoice_id}`),
      { params: Promise.resolve({ invoiceId: invoice.invoice_id }) },
    )
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith(`/api/v1/payments/invoices/${invoice.invoice_id}`, {
      backendToken: BACKEND_TOKEN,
      headers: { 'x-request-id': REQUEST_ID },
    })
  })

  it('lists payments', async () => {
    backend.mockResolvedValue({ data: { items: [] }, status: 200, requestId: null })
    const response = await getPayments(getRequest('/bff/billing/payments'))
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith('/api/v1/payments', {
      backendToken: BACKEND_TOKEN,
      headers: { 'x-request-id': REQUEST_ID },
    })
  })
})
