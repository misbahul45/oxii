import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { BffError, bffRequest } from '@/lib/api/bff-client'
import { SubscriptionPage } from './subscription-page'
import { currentSubscriptionSchema, subscriptionResultSchema } from './subscription'

vi.mock('@/lib/api/bff-client', async (original) => ({
  ...(await original<typeof import('@/lib/api/bff-client')>()),
  bffRequest: vi.fn(),
}))

const KEY = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

const subscription = {
  subscription_id: '41000000-0000-4000-8000-000000000004',
  status: 'TRIALING' as const,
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
    plan_id: '30000000-0000-4000-8000-000000000003',
    code: 'TRIAL',
    name: 'Uji Coba',
    description: 'Paket masa uji gratis.',
    price: { amount: '0', currency: 'IDR' as const },
    billing_interval: 'MONTHLY' as const,
    trial_duration_days: 14,
    status: 'ACTIVE' as const,
    effective_at: '2026-01-01T00:00:00Z',
    entitlements: [
      {
        feature_code: 'ai.run',
        metric_code: 'AI_REQUEST',
        enabled: true,
        quota_limit: '20',
        reset_policy: 'MONTHLY' as const,
      },
    ],
  },
  quota: [
    {
      metric_code: 'AI_REQUEST',
      used: 5,
      limit: 20,
      remaining: 15,
      window_start: '2026-01-01T00:00:00Z',
      window_end: '2026-02-01T00:00:00Z',
    },
  ],
  scheduled: null,
}

const trialResult = { subscription, scheduled: null }

const empty = {
  current: null,
  plans: [{ plan: current.plan, version: 1 }],
  history: [],
  cancel_at_period_end: false,
}
const overview = { ...empty, current }

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <SubscriptionPage />
    </QueryClientProvider>,
  )
}

function postCalls() {
  return vi.mocked(bffRequest).mock.calls.filter(([, options]) => options?.method === 'POST')
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.resetAllMocks()
})

it.each(['PENDING_PAYMENT', 'EXPIRED'])('menjelaskan kuota nonaktif untuk %s', async (status) => {
  vi.mocked(bffRequest).mockResolvedValue({
    ...overview,
    current: { ...current, subscription: { ...current.subscription, status }, quota: [] },
  })
  renderPage()
  expect(await screen.findByText('No active quota for this period.')).toBeTruthy()
})

it('menampilkan data langganan berjalan beserta sisa kuota per metrik', async () => {
  expect(currentSubscriptionSchema.safeParse(current).success).toBe(true)
  vi.mocked(bffRequest).mockResolvedValue(overview)
  renderPage()
  expect(await screen.findByText('Uji Coba')).toBeTruthy()
  expect(screen.getByText('Trial')).toBeTruthy()
  expect(screen.getByText('Free')).toBeTruthy()
  expect(screen.getByText('Jan 1, 2026 – Jan 15, 2026')).toBeTruthy()
  expect(screen.getByText('AI requests')).toBeTruthy()
  expect(screen.getByText('Used 5 of 20')).toBeTruthy()
  expect(screen.getByText('15 remaining')).toBeTruthy()
  expect(screen.getByText('Usage window Jan 1, 2026 – Feb 1, 2026')).toBeTruthy()
  expect(screen.queryByText('Scheduled plan change')).toBeNull()
})

it('menampilkan jadwal perubahan paket bila ada', async () => {
  vi.mocked(bffRequest).mockResolvedValue({
    ...overview,
    current: {
      ...current,
      scheduled: {
        ...subscription,
        subscription_id: '42000000-0000-4000-8000-000000000004',
        status: 'PENDING_PAYMENT' as const,
        period_start: '2026-01-15T00:00:00Z',
        period_end: '2027-01-15T00:00:00Z',
        reason: 'Checkout to PROFESSIONAL',
      },
    },
  })
  renderPage()
  expect(await screen.findByText('Scheduled plan change')).toBeTruthy()
  expect(screen.getByText('Pending payment')).toBeTruthy()
  expect(screen.getByText('Starts Jan 15, 2026')).toBeTruthy()
  expect(screen.getByText('Checkout to PROFESSIONAL')).toBeTruthy()
})

it('menampilkan state belum berlangganan lalu memulai masa uji dan menyegarkan', async () => {
  expect(subscriptionResultSchema.safeParse(trialResult).success).toBe(true)
  let started = false
  vi.mocked(bffRequest).mockImplementation(async (_path, options) => {
    if (options?.method === 'POST') {
      started = true
      return trialResult
    }
    return started ? overview : empty
  })
  const user = userEvent.setup()
  renderPage()
  expect(await screen.findByText('No subscription yet')).toBeTruthy()
  await user.click(screen.getByRole('button', { name: 'Start free trial' }))
  const [path, options] = postCalls()[0] ?? []
  expect(path).toBe('/bff/subscriptions')
  expect(options?.body).toEqual({ action: 'START_TRIAL', expected_version: 0, confirm: true })
  expect(options?.headers?.['Idempotency-Key']).toMatch(KEY)
  expect(await screen.findByText('Uji Coba')).toBeTruthy()
  expect(screen.getByText('Trial')).toBeTruthy()
})

it('requires confirmation before scheduling cancellation', async () => {
  vi.mocked(bffRequest).mockImplementation(async (_, options) =>
    options?.method === 'POST' ? trialResult : overview,
  )
  const user = userEvent.setup()
  renderPage()
  await user.click(await screen.findByRole('button', { name: 'Cancel at period end' }))
  expect(postCalls()).toHaveLength(0)
  await user.click(screen.getByRole('button', { name: 'Go back' }))
  expect(postCalls()).toHaveLength(0)
  await user.click(screen.getByRole('button', { name: 'Cancel at period end' }))
  await user.click(screen.getByRole('button', { name: 'Confirm cancellation' }))
  expect(postCalls()[0]?.[1]?.body).toEqual({
    action: 'CANCEL_AT_PERIOD_END',
    expected_version: 1,
    confirm: true,
  })
})

it('menampilkan kegagalan muat secara eksplisit tanpa tombol mulai masa uji', async () => {
  vi.mocked(bffRequest).mockRejectedValue(
    new BffError({
      status: 502,
      code: 'UPSTREAM_ERROR',
      message: 'The upstream service returned an error',
    }),
  )
  renderPage()
  const alert = await screen.findByRole('alert')
  expect(alert.textContent).toContain('Could not load subscription')
  expect(alert.textContent).toContain('The upstream service returned an error')
  expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Start free trial' })).toBeNull()
})

it('mencoba ulang masa uji dengan Idempotency-Key yang sama setelah kegagalan tak pasti', async () => {
  let attempts = 0
  vi.mocked(bffRequest).mockImplementation(async (_path, options) => {
    if (options?.method === 'POST') {
      attempts += 1
      if (attempts === 1) {
        throw new BffError({
          status: 503,
          code: 'UPSTREAM_ERROR',
          message: 'The upstream service returned an error',
        })
      }
      return trialResult
    }
    return empty
  })
  const user = userEvent.setup()
  renderPage()
  await screen.findByText('No subscription yet')
  await user.click(screen.getByRole('button', { name: 'Start free trial' }))
  expect(await screen.findByText('Request failed')).toBeTruthy()
  await user.click(screen.getByRole('button', { name: 'Start free trial' }))
  const posts = postCalls()
  expect(posts).toHaveLength(2)
  expect(posts[1]).toEqual(posts[0])
  expect(posts[0]?.[1]?.headers?.['Idempotency-Key']).toMatch(KEY)
})

it('memakai Idempotency-Key baru setelah penolakan pasti dari server', async () => {
  let attempts = 0
  vi.mocked(bffRequest).mockImplementation(async (_path, options) => {
    if (options?.method === 'POST') {
      attempts += 1
      if (attempts === 1) {
        throw new BffError({
          status: 422,
          code: 'VALIDATION_ERROR',
          message: 'The trial plan has no trial duration',
        })
      }
      return trialResult
    }
    return empty
  })
  const user = userEvent.setup()
  renderPage()
  await screen.findByText('No subscription yet')
  await user.click(screen.getByRole('button', { name: 'Start free trial' }))
  expect(await screen.findByText('Request failed')).toBeTruthy()
  await user.click(screen.getByRole('button', { name: 'Start free trial' }))
  const posts = postCalls()
  expect(posts).toHaveLength(2)
  expect(posts[0]?.[1]?.headers?.['Idempotency-Key']).toMatch(KEY)
  expect(posts[1]?.[1]?.headers?.['Idempotency-Key']).toMatch(KEY)
  expect(posts[0]?.[1]?.headers?.['Idempotency-Key']).not.toBe(
    posts[1]?.[1]?.headers?.['Idempotency-Key'],
  )
})
