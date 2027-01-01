import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { bffRequest } from '@/lib/api/bff-client'
import { PaymentsPage } from './payments-page'

vi.mock('@/lib/api/bff-client', async (original) => ({
  ...(await original<typeof import('@/lib/api/bff-client')>()),
  bffRequest: vi.fn(),
}))

const bff = vi.mocked(bffRequest)

const invoice = {
  invoice_id: '51000000-0000-4000-8000-000000000001',
  subscription_id: '41000000-0000-4000-8000-000000000004',
  provider: 'sandbox',
  provider_invoice_id: 'sandbox-abc123',
  amount: '100000',
  currency: 'IDR' as const,
  status: 'PAID' as const,
  plan_id: '30000000-0000-4000-8000-000000000002',
  plan_version: 1,
  period_start: '2026-01-01T00:00:00Z',
  period_end: '2026-02-01T00:00:00Z',
  issued_at: '2026-01-01T00:00:00Z',
  paid_at: '2026-01-01T01:00:00Z',
}

const payment = {
  payment_id: '61000000-0000-4000-8000-000000000001',
  invoice_id: invoice.invoice_id,
  provider: 'sandbox',
  provider_payment_id: 'pay-abc123',
  amount: '100000',
  currency: 'IDR' as const,
  status: 'VERIFIED' as const,
  recorded_at: '2026-01-01T01:00:00Z',
}

const overviewEmpty = {
  current: null,
  cancel_at_period_end: false,
  plans: [],
  history: [],
}

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <PaymentsPage />
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

it('shows invoices and verified payments in Indonesian', async () => {
  bff.mockImplementation(async (path: string) => {
    if (path === '/bff/billing/invoices') return { items: [invoice] }
    if (path === '/bff/billing/payments') return { items: [payment] }
    return overviewEmpty
  })
  renderPage()
  expect(await screen.findByText('sandbox-abc123')).toBeTruthy()
  expect(screen.getByText('Lunas')).toBeTruthy()
  expect(screen.getByText('Terverifikasi')).toBeTruthy()
  expect(screen.getAllByText('Rp100,000').length).toBeGreaterThan(0)
  expect(screen.getByText('Tagihan dan pembayaran')).toBeTruthy()
})

it('shows empty states when there is nothing yet', async () => {
  bff.mockImplementation(async (path: string) => {
    if (path === '/bff/billing/invoices' || path === '/bff/billing/payments') return { items: [] }
    return overviewEmpty
  })
  renderPage()
  expect(await screen.findByText('Belum ada tagihan.')).toBeTruthy()
  expect(screen.getByText('Belum ada pembayaran tercatat.')).toBeTruthy()
  expect(screen.queryByText('Checkout menunggu pembayaran')).toBeNull()
})

it('offers checkout for a subscription waiting for payment and posts with an idempotency key', async () => {
  const pending = {
    subscription_id: invoice.subscription_id,
    status: 'PENDING_PAYMENT' as const,
    plan_id: invoice.plan_id,
    plan_version: 1,
    version: 2,
    period_start: '2026-01-01T00:00:00Z',
    period_end: '2026-02-01T00:00:00Z',
    reason: 'Checkout to Starter',
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
  }
  const plan = {
    plan_id: invoice.plan_id,
    code: 'STARTER',
    name: 'Starter',
    description: 'Paket Starter.',
    price: { amount: '100000', currency: 'IDR' as const },
    billing_interval: 'MONTHLY' as const,
    trial_duration_days: 0,
    status: 'ACTIVE' as const,
    effective_at: '2026-01-01T00:00:00Z',
    entitlements: [],
  }
  let checkedOut = false
  bff.mockImplementation(
    async (
      path: string,
      options?: { method?: string; headers?: Record<string, string>; body?: unknown },
    ) => {
      if (path === '/bff/billing/invoices' && options?.method === 'POST') {
        expect(options.headers?.['Idempotency-Key']).toMatch(
          /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i,
        )
        checkedOut = true
        return {
          invoice,
          checkout: {
            provider: 'sandbox',
            provider_invoice_id: 'sandbox-abc123',
            status: 'PENDING',
          },
        }
      }
      if (path === '/bff/billing/invoices') return { items: checkedOut ? [invoice] : [] }
      if (path === '/bff/billing/payments') return { items: [] }
      return {
        ...overviewEmpty,
        current: { subscription: pending, plan, quota: [], scheduled: null },
      }
    },
  )
  renderPage()
  const button = await screen.findByRole('button', { name: 'Buat checkout faktur' })
  await userEvent.click(button)
  expect(await screen.findByText('sandbox-abc123')).toBeTruthy()
  expect(bff).toHaveBeenCalledWith(
    '/bff/billing/invoices',
    expect.objectContaining({ method: 'POST', body: { subscription_id: invoice.subscription_id } }),
  )
})
