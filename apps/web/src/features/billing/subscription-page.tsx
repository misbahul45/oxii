'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CalendarRange, Clock3, Gauge } from 'lucide-react'
import { useRef, type ReactNode } from 'react'

import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { BffError, bffRequest } from '@/lib/api/bff-client'
import { amount, date } from './display'
import {
  currentSubscriptionSchema,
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
const rupiah = (value: string) => (value === '0' ? 'Gratis' : `Rp${amount(value)}`)

function isMissingSubscription(error: unknown) {
  return error instanceof BffError && error.status === 404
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
          Terpakai {count(item.used)} dari {limit === null ? 'batas tak terbatas' : count(limit)}
        </span>
      </div>
      {limit !== null && <Progress className="mt-2" value={ratio} aria-hidden="true" />}
      <div className="mt-2 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[13px] text-muted-foreground">
        <span className="font-medium text-foreground tabular-nums">
          Sisa {item.remaining === null ? 'tak terbatas' : count(item.remaining)}
        </span>
        <span>
          Jendela {date(item.window_start)} – {date(item.window_end)}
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
          Perubahan paket terjadwal
        </CardTitle>
        <CardDescription>Perubahan ini berlaku otomatis pada tanggal efektifnya.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status={scheduled.status} />
          <span className="text-sm text-muted-foreground">
            Berlaku {date(scheduled.period_start)}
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
  const retryKey = useRef('')
  const subscription = useQuery({
    queryKey: SUBSCRIPTION_QUERY_KEY,
    queryFn: async () =>
      currentSubscriptionSchema.parse(await bffRequest('/bff/subscriptions/current')),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: 'always',
  })
  const startTrial = useMutation({
    mutationFn: async () => {
      retryKey.current ||= crypto.randomUUID()
      return subscriptionResultSchema.parse(
        await bffRequest('/bff/subscriptions', {
          method: 'POST',
          headers: { 'Idempotency-Key': retryKey.current },
          body: {},
        }),
      )
    },
    onSuccess: () => {
      retryKey.current = ''
      void queryClient.invalidateQueries({ queryKey: SUBSCRIPTION_QUERY_KEY })
    },
    onError: (error) => {
      if (error instanceof BffError && error.status < 500 && error.status !== 408) {
        retryKey.current = ''
      }
    },
  })

  const data = subscription.data
  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Langganan"
        description="Status langganan ruang usaha ini, paket aktif, dan sisa kuota pemakaian."
      />
      {subscription.isPending ? (
        <p role="status">Memuat langganan…</p>
      ) : subscription.isError ? (
        isMissingSubscription(subscription.error) ? (
          <Card className="mx-auto w-full max-w-xl">
            <CardHeader>
              <CardTitle>Belum ada langganan</CardTitle>
              <CardDescription>
                Ruang usaha ini belum memiliki langganan. Mulai masa uji gratis untuk memakai fitur
                OXII.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {startTrial.isError && (
                <Alert variant="destructive" role="alert">
                  <AlertTitle>Masa uji gagal dimulai</AlertTitle>
                  <AlertDescription>
                    {failureMessage(
                      startTrial.error,
                      'Server belum mengonfirmasi permintaan ini. Tekan tombol yang sama untuk mencoba kembali.',
                    )}
                  </AlertDescription>
                </Alert>
              )}
              <Button
                className="h-10 px-4 font-semibold"
                disabled={startTrial.isPending}
                onClick={() => startTrial.mutate()}
              >
                {startTrial.isPending ? 'Memulai masa uji…' : 'Mulai masa uji'}
              </Button>
            </CardContent>
          </Card>
        ) : (
          <ErrorState
            title="Langganan tidak dapat dimuat"
            description={failureMessage(
              subscription.error,
              'Data langganan tidak dapat dibaca dari server. Coba lagi.',
            )}
            onRetry={() => subscription.refetch()}
            retryLabel="Coba lagi"
          />
        )
      ) : !data ? (
        <p role="status">Memuat langganan…</p>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex flex-wrap items-center gap-2.5">
                <span className="font-heading text-xl font-bold tracking-tight">
                  {data.plan.name}
                </span>
                <StatusBadge status={data.subscription.status} />
              </CardTitle>
              {data.plan.description && <CardDescription>{data.plan.description}</CardDescription>}
            </CardHeader>
            <CardContent>
              <dl className="divide-y rounded-lg border px-3">
                <Row label="Harga">
                  {rupiah(data.plan.price.amount)}
                  <span className="ml-1 text-[13px] font-normal text-muted-foreground">
                    / {data.plan.billing_interval === 'YEARLY' ? 'tahun' : 'bulan'}
                  </span>
                </Row>
                <Row label="Periode langganan">
                  {date(data.subscription.period_start)} – {date(data.subscription.period_end)}
                </Row>
                <Row label="Versi paket">{data.subscription.plan_version}</Row>
              </dl>
              <p className="mt-4 flex items-center gap-2 text-[13px] text-muted-foreground">
                <CalendarRange aria-hidden="true" className="size-4" />
                Perpanjangan dan perubahan paket dikelola administrator platform.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Gauge aria-hidden="true" className="size-5" />
                Sisa kuota
              </CardTitle>
              <CardDescription>
                Pemakaian tiap metrik pada jendela pengukuran saat ini.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {data.quota.length === 0 ? (
                <p className="text-muted-foreground">
                  {['EXPIRED', 'PENDING_PAYMENT'].includes(data.subscription.status)
                    ? 'Tidak ada kuota aktif untuk periode ini.'
                    : 'Paket ini tidak memantau kuota per metrik.'}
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
          {data.scheduled && <ScheduledCard scheduled={data.scheduled} />}
        </>
      )}
    </main>
  )
}
