'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CalendarRange, Clock3, Gauge } from 'lucide-react'
import Link from 'next/link'
import { useRef, useState, type ReactNode } from 'react'

import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { BffError, bffRequest } from '@/lib/api/bff-client'
import { amount, date } from './display'
import {
  overviewSchema,
  type SubscriptionCommand,
  metricLabel,
  statusLabel,
  subscriptionResultSchema,
  type QuotaView,
  type SubscriptionStatus,
  type SubscriptionView,
} from './subscription'

const SUBSCRIPTION_QUERY_KEY = ['subscription', 'current'] as const

const STATUS_BADGE: Record<SubscriptionStatus, string> = {
  TRIALING: 'bg-info/5 text-info',
  PENDING_PAYMENT: 'bg-warning/10 text-warning',
  ACTIVE: 'bg-success/5 text-success',
  PAST_DUE: 'bg-warning/10 text-warning',
  CANCELED: 'bg-muted text-muted-foreground',
  EXPIRED: 'bg-muted text-muted-foreground',
}

const count = (value: number) => value.toLocaleString('en-US')
const rupiah = (value: string) => (value === '0' ? 'Free' : `Rp${amount(value)}`)
const activity = {
  START_TRIAL: 'Trial started',
  CHANGE_PLAN: 'Plan change requested',
  CANCEL_AT_PERIOD_END: 'Cancellation scheduled',
}

function failureMessage(error: unknown, fallback: string) {
  return error instanceof Error && error.message.trim().length > 0 ? error.message : fallback
}

function StatusBadge({ status }: { status: SubscriptionStatus }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[status]}`}
    >
      <span className="size-1.5 rounded-full bg-current" />
      {statusLabel(status)}
    </span>
  )
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-3">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="font-medium tabular-nums">{children}</dd>
    </div>
  )
}

function QuotaRow({ item }: { item: QuotaView }) {
  const limit = item.limit
  const ratio = limit !== null && limit > 0 ? Math.min(100, (item.used / limit) * 100) : 0
  return (
    <li className="py-4 first:pt-0 last:pb-0">
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
        <span className="font-medium">{metricLabel(item.metric_code)}</span>
        <span className="font-semibold tabular-nums">
          Used {count(item.used)} of {limit === null ? 'unlimited' : count(limit)}
        </span>
      </div>
      {limit !== null && <Progress className="mt-2" value={ratio} aria-hidden="true" />}
      <div className="mt-2 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[13px] text-muted-foreground">
        <span className="font-medium text-foreground tabular-nums">
          {item.remaining === null ? 'Unlimited' : count(item.remaining)} remaining
        </span>
        <span>
          Usage window {date(item.window_start)} – {date(item.window_end)}
        </span>
      </div>
    </li>
  )
}

function ScheduledCard({ scheduled }: { scheduled: SubscriptionView }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Clock3 aria-hidden="true" className="size-5" />
          Scheduled plan change
        </CardTitle>
        <CardDescription>
          The new plan requires verified payment before access starts.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status={scheduled.status} />
          <span className="text-sm text-muted-foreground">
            Starts {date(scheduled.period_start)}
          </span>
        </div>
        {scheduled.reason && (
          <p className="text-[13px] text-muted-foreground">{scheduled.reason}</p>
        )}
      </CardContent>
    </Card>
  )
}

export function SubscriptionPage() {
  const queryClient = useQueryClient()
  const retry = useRef({ body: '', key: '' })
  const [review, setReview] = useState<{
    command: SubscriptionCommand
    title: string
    detail: string
  }>()
  const subscription = useQuery({
    queryKey: SUBSCRIPTION_QUERY_KEY,
    queryFn: async () => overviewSchema.parse(await bffRequest('/bff/subscriptions')),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: 'always',
  })
  const submit = useMutation({
    mutationFn: async (command: SubscriptionCommand) => {
      const body = JSON.stringify(command)
      if (retry.current.body !== body) retry.current = { body, key: crypto.randomUUID() }
      return subscriptionResultSchema.parse(
        await bffRequest('/bff/subscriptions', {
          method: 'POST',
          headers: { 'Idempotency-Key': retry.current.key },
          body: command,
        }),
      )
    },
    onSuccess: () => {
      retry.current = { body: '', key: '' }
      setReview(undefined)
      return queryClient.invalidateQueries({ queryKey: SUBSCRIPTION_QUERY_KEY })
    },
    onError: (error) => {
      if (error instanceof BffError && error.status < 500 && error.status !== 408) {
        retry.current = { body: '', key: '' }
        if (error.status === 409) {
          setReview(undefined)
          void queryClient.invalidateQueries({ queryKey: SUBSCRIPTION_QUERY_KEY })
        }
      }
    },
  })

  const overview = subscription.data
  const data = overview?.current
  const trial = overview?.plans.find(({ plan }) => plan.code === 'TRIAL')
  const canChange =
    data &&
    !data.scheduled &&
    !overview?.cancel_at_period_end &&
    ['TRIALING', 'ACTIVE', 'EXPIRED'].includes(data.subscription.status)
  const failure = submit.isError && (
    <Alert variant="destructive" role="alert">
      <AlertTitle>Request failed</AlertTitle>
      <AlertDescription>
        {failureMessage(submit.error, 'Try again to check whether the request succeeded.')}
      </AlertDescription>
    </Alert>
  )
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader
        title="Subscription"
        description="Manage your plan and track usage for this business."
        actions={
          <Button variant="outline" asChild>
            <Link href="/billing/payments">Invoices and payments</Link>
          </Button>
        }
      />
      {!review && failure}
      {subscription.isPending ? (
        <p role="status">Loading subscription…</p>
      ) : subscription.isError ? (
        <ErrorState
          title="Could not load subscription"
          description={failureMessage(subscription.error, 'Check your connection and try again.')}
          onRetry={() => subscription.refetch()}
          retryLabel="Try again"
        />
      ) : !data ? (
        <Card className="mx-auto w-full max-w-xl">
          <CardHeader>
            <CardTitle>No subscription yet</CardTitle>
            <CardDescription>
              {trial
                ? `Try OXII free for ${trial.plan.trial_duration_days} days. No automatic charge.`
                : 'No trial plan is available right now.'}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Button
              className="h-10 px-4 font-semibold"
              disabled={!trial || submit.isPending}
              onClick={() =>
                submit.mutate({ action: 'START_TRIAL', confirm: true, expected_version: 0 })
              }
            >
              {submit.isPending ? 'Starting trial…' : 'Start free trial'}
            </Button>
          </CardContent>
        </Card>
      ) : (
        <>
          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex flex-wrap items-center gap-2.5">
                  <span className="font-heading text-xl font-bold tracking-tight">
                    {data.plan.name}
                  </span>
                  <StatusBadge status={data.subscription.status} />
                </CardTitle>
                {data.plan.description && (
                  <CardDescription>{data.plan.description}</CardDescription>
                )}
              </CardHeader>
              <CardContent>
                <dl className="divide-y rounded-lg border px-3">
                  <Row label="Price">
                    {rupiah(data.plan.price.amount)}
                    <span className="ml-1 text-[13px] font-normal text-muted-foreground">
                      / {data.plan.billing_interval === 'YEARLY' ? 'year' : 'month'}
                    </span>
                  </Row>
                  <Row label="Billing period">
                    {date(data.subscription.period_start)} – {date(data.subscription.period_end)}
                  </Row>
                  <Row label="Plan version">{data.subscription.plan_version}</Row>
                </dl>
                <p className="mt-4 flex items-center gap-2 text-[13px] text-muted-foreground">
                  <CalendarRange aria-hidden="true" className="size-4" />
                  {overview.cancel_at_period_end
                    ? `Cancellation scheduled for ${date(data.subscription.period_end)}.`
                    : data.subscription.status === 'PENDING_PAYMENT'
                      ? 'Access starts after payment verification. Checkout is not available yet.'
                      : 'Dates are shown in UTC.'}
                </p>
                {canChange && data.subscription.status !== 'EXPIRED' && (
                  <Button
                    className="mt-3"
                    variant="outline"
                    disabled={submit.isPending}
                    onClick={() =>
                      setReview({
                        title: 'Cancel at period end?',
                        detail: `Access continues until ${new Date(data.subscription.period_end).toUTCString()}. The plan will not renew.`,
                        command: {
                          action: 'CANCEL_AT_PERIOD_END',
                          expected_version: data.subscription.version,
                          confirm: true,
                        },
                      })
                    }
                  >
                    Cancel at period end
                  </Button>
                )}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Gauge aria-hidden="true" className="size-5" />
                  Usage and limits
                </CardTitle>
                <CardDescription>Consumption during the current usage window.</CardDescription>
              </CardHeader>
              <CardContent>
                {data.quota.length === 0 ? (
                  <p className="text-muted-foreground">
                    {['EXPIRED', 'PENDING_PAYMENT'].includes(data.subscription.status)
                      ? 'No active quota for this period.'
                      : 'This plan has no metered features.'}
                  </p>
                ) : (
                  <ul className="divide-y">
                    {data.quota.map((item) => (
                      <QuotaRow key={item.metric_code} item={item} />
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>
          {data.scheduled && <ScheduledCard scheduled={data.scheduled} />}
          {canChange && (
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Available plans</h2>
              <div className="grid gap-4 md:grid-cols-3">
                {overview.plans
                  .filter(
                    ({ plan }) =>
                      plan.code !== 'TRIAL' &&
                      (data.subscription.status === 'EXPIRED' ||
                        plan.plan_id !== data.plan.plan_id),
                  )
                  .map(({ plan, version }) => {
                    const ai = plan.entitlements.find((item) => item.feature_code === 'ai.run')
                    const price = `${rupiah(plan.price.amount)} / ${plan.billing_interval === 'YEARLY' ? 'year' : 'month'}`
                    return (
                      <Card key={plan.plan_id}>
                        <CardHeader>
                          <CardTitle>{plan.name}</CardTitle>
                          <CardDescription>{price}</CardDescription>
                        </CardHeader>
                        <CardContent className="mt-auto space-y-4">
                          <p className="text-sm">
                            {ai?.enabled
                              ? `${ai.quota_limit ?? 'Unlimited'} AI requests`
                              : 'AI not included'}
                          </p>
                          <Button
                            className="w-full"
                            variant="outline"
                            disabled={submit.isPending}
                            onClick={() =>
                              setReview({
                                title: `Switch to ${plan.name}?`,
                                detail: `${price}. ${data.subscription.status === 'TRIALING' ? 'Your trial ends immediately. ' : data.subscription.status === 'ACTIVE' ? `Scheduled for ${date(data.subscription.period_end)}. ` : ''}Access requires verified payment. Checkout is not available yet.`,
                                command: {
                                  action: 'CHANGE_PLAN',
                                  expected_version: data.subscription.version,
                                  plan_id: plan.plan_id,
                                  plan_version: version,
                                  confirm: true,
                                },
                              })
                            }
                          >
                            Choose {plan.name}
                          </Button>
                        </CardContent>
                      </Card>
                    )
                  })}
              </div>
            </section>
          )}
          {!!overview.history.length && (
            <Card>
              <CardHeader>
                <CardTitle>Recent requests</CardTitle>
              </CardHeader>
              <CardContent>
                <ol className="divide-y">
                  {overview.history.map((entry) => (
                    <li
                      key={entry.recorded_at}
                      className="flex flex-wrap justify-between gap-2 py-3 text-sm"
                    >
                      <span>{activity[entry.action]}</span>
                      <span className="text-muted-foreground">
                        {overview.plans.find((o) => o.plan.plan_id === entry.plan_id)?.plan.name} ·
                        v{entry.plan_version} · {date(entry.recorded_at)}
                      </span>
                    </li>
                  ))}
                </ol>
              </CardContent>
            </Card>
          )}
          <Dialog
            open={!!review}
            onOpenChange={(open) => {
              if (!open && !submit.isPending) {
                setReview(undefined)
                submit.reset()
              }
            }}
          >
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{review?.title}</DialogTitle>
                <DialogDescription>{review?.detail}</DialogDescription>
              </DialogHeader>
              {failure}
              <DialogFooter>
                <Button
                  variant="outline"
                  disabled={submit.isPending}
                  onClick={() => {
                    setReview(undefined)
                    submit.reset()
                  }}
                >
                  Go back
                </Button>
                <Button
                  disabled={submit.isPending}
                  onClick={() => review && submit.mutate(review.command)}
                >
                  {review?.command.action === 'CANCEL_AT_PERIOD_END'
                    ? 'Confirm cancellation'
                    : 'Confirm change'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </>
      )}
    </main>
  )
}
