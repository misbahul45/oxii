import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { BffError, bffRequest } from '@/lib/api/bff-client'
import { Editor } from './editor'
import { toPlan, changeSchema, revisionSchema } from './plans'

vi.mock('@/lib/api/bff-client', async (original) => ({
  ...(await original<typeof import('@/lib/api/bff-client')>()),
  bffRequest: vi.fn(),
}))

const current = {
  version: 4,
  recorded_at: '2026-01-01T00:00:00Z',
  actor_account_id: '10000000-0000-4000-8000-000000000001',
  reason: 'First price',
  plan: {
    plan_id: '30000000-0000-4000-8000-000000000003',
    name: 'Starter',
    code: 'STARTER',
    price: { amount: '100', currency: 'IDR' as const },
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
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.resetAllMocks()
})

it('labels the initial catalog without attributing it to an administrator', () => {
  const revision = revisionSchema.parse({ ...current, actor_account_id: null })
  expect(toPlan({ current: revision, scheduled: null }).active.actor).toBe('System')
})

async function review() {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe = vi.fn()
      unobserve = vi.fn()
      disconnect = vi.fn()
    },
  )
  const user = userEvent.setup()
  const reload = vi.fn()
  render(
    <Editor
      plan={toPlan({ current, scheduled: null })}
      close={vi.fn()}
      reload={reload}
      apply={vi.fn()}
    />,
  )
  await user.click(screen.getByRole('switch', { name: 'AI requests' }))
  await user.type(screen.getByLabelText('Reason for change'), 'Retire access')
  await user.click(screen.getByRole('button', { name: 'Review changes' }))
  expect(bffRequest).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'Confirm changes' }))
  return { user, reload }
}

it('requires review and retries the same confirmed change after an uncertain failure', async () => {
  vi.mocked(bffRequest).mockRejectedValue(new Error('offline'))
  const { user } = await review()
  await user.click(await screen.findByRole('button', { name: 'Retry' }))
  const requests = vi.mocked(bffRequest).mock.calls
  expect(requests).toHaveLength(2)
  expect(requests[1]).toEqual(requests[0])
  expect(requests[0]?.[1]?.headers?.['Idempotency-Key']).toBeTruthy()
  expect(requests[0]?.[1]?.body).toEqual({
    plan_id: current.plan.plan_id,
    expected_version: 4,
    effective_at: null,
    reason: 'Retire access',
    confirm: true,
    entitlement_changes: [{ ...current.plan.entitlements[0], enabled: false, quota_limit: null }],
  })
})

it('reloads on conflict instead of retrying a stale version', async () => {
  vi.mocked(bffRequest).mockRejectedValue(new BffError({ status: 409, code: 'STALE', message: '' }))
  const { reload } = await review()
  expect(reload).toHaveBeenCalledOnce()
})

it.each(['1.2', '1000000000000', '01', '-1'])('rejects invalid rupiah amounts %s', (amount) => {
  expect(
    changeSchema.safeParse({
      plan_id: current.plan.plan_id,
      expected_version: 4,
      effective_at: null,
      reason: 'New rate',
      confirm: true,
      price: { amount, currency: 'IDR' },
    }).success,
  ).toBe(false)
})
