'use client'

import { Loader2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useAcknowledgeSignal, useReviewSignal } from '../hooks/use-signals'
import { signalAcknowledgeBodySchema, signalReviewBodySchema } from '../schemas/signals.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function SignalsPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const reviewMutation = useReviewSignal()
  const ackMutation = useAcknowledgeSignal()
  const [baselineStart, setBaselineStart] = useState('')
  const [baselineEnd, setBaselineEnd] = useState('')
  const [currentStart, setCurrentStart] = useState('')
  const [currentEnd, setCurrentEnd] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [confirmingAck, setConfirmingAck] = useState(false)
  const [ackReason, setAckReason] = useState('')
  const [ackError, setAckError] = useState<string | null>(null)
  const signal = reviewMutation.data
  const receipt = ackMutation.data
  const acknowledged =
    signal?.status === 'acknowledged'
      ? signal
      : receipt &&
          receipt.alert_id === signal?.alert_id &&
          receipt.evidence_version === signal.evidence_version
        ? receipt
        : undefined

  function handleReview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = signalReviewBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      baseline_start: baselineStart,
      baseline_end: baselineEnd,
      current_start: currentStart,
      current_end: currentEnd,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Periode tidak valid.')
      return
    }
    setConfirmingAck(false)
    setAckReason('')
    setAckError(null)
    reviewMutation.mutate({ body: parsed.data, idempotencyKey: crypto.randomUUID() })
  }

  function handleAcknowledge() {
    if (!workspaceSlug || !signal) return
    setAckError(null)
    const parsed = signalAcknowledgeBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      expected_version: signal.evidence_version,
      reason: ackReason,
    })
    if (!parsed.success) {
      setAckError(parsed.error.issues[0]?.message ?? 'Pengakuan tidak valid.')
      return
    }
    ackMutation.mutate(
      { alertId: signal.alert_id, body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => setConfirmingAck(false),
        onError: (error) =>
          setAckError(errorMessage(error, 'Sinyal tidak dapat diakui. Coba lagi.')),
      },
    )
  }

  if (workspaceQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat bisnis…</p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceSlug) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Bisnis belum dapat dimuat"
            description={errorMessage(
              workspaceQuery.error,
              'Muat ulang data bisnis dari sesi Anda.',
            )}
            onRetry={() => workspaceQuery.refetch()}
            retryLabel="Coba lagi"
          />
        </div>
      </main>
    )
  }

  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Kecerdasan Proaktif"
        description={`Sinyal penurunan pendapatan untuk bisnis ${workspaceQuery.data?.name ?? workspaceSlug}. Angka dihitung deterministik dari pesanan terpenuhi.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Tinjau sinyal pendapatan</CardTitle>
          <CardDescription>
            Bandingkan dua periode dengan panjang yang sama. Data yang tidak sebanding menghasilkan
            status bukti tidak cukup, bukan angka karangan.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleReview} className="flex flex-col gap-3">
            {formError ? (
              <Alert variant="destructive">
                <AlertTitle>Periode tidak valid</AlertTitle>
                <AlertDescription>{formError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="signal-baseline-start">Awal baseline</Label>
                <Input
                  id="signal-baseline-start"
                  type="date"
                  value={baselineStart}
                  onChange={(event) => setBaselineStart(event.target.value)}
                  disabled={reviewMutation.isPending}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="signal-baseline-end">Akhir baseline</Label>
                <Input
                  id="signal-baseline-end"
                  type="date"
                  value={baselineEnd}
                  onChange={(event) => setBaselineEnd(event.target.value)}
                  disabled={reviewMutation.isPending}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="signal-current-start">Awal periode kini</Label>
                <Input
                  id="signal-current-start"
                  type="date"
                  value={currentStart}
                  onChange={(event) => setCurrentStart(event.target.value)}
                  disabled={reviewMutation.isPending}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="signal-current-end">Akhir periode kini</Label>
                <Input
                  id="signal-current-end"
                  type="date"
                  value={currentEnd}
                  onChange={(event) => setCurrentEnd(event.target.value)}
                  disabled={reviewMutation.isPending}
                />
              </div>
            </div>
            <div>
              <Button type="submit" disabled={reviewMutation.isPending}>
                {reviewMutation.isPending ? 'Meninjau…' : 'Tinjau sinyal'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {reviewMutation.error ? (
        <Alert variant="destructive">
          <AlertTitle>Bukti belum cukup untuk sinyal</AlertTitle>
          <AlertDescription>
            {errorMessage(
              reviewMutation.error,
              'Tidak ada penurunan yang terdeteksi atau periode tidak sebanding.',
            )}
          </AlertDescription>
        </Alert>
      ) : null}

      {signal ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-2">
              Sinyal penurunan pendapatan
              <Badge variant="secondary">{acknowledged?.status ?? signal.status}</Badge>
            </CardTitle>
            <CardDescription>
              Zona waktu {signal.timezone} · mata uang {signal.currency} · versi bukti{' '}
              {signal.evidence_version}.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <dl className="grid gap-2 text-sm sm:grid-cols-3">
              <div>
                <dt className="text-muted-foreground">
                  Baseline {signal.baseline_start} s.d. {signal.baseline_end}
                </dt>
                <dd className="font-medium">{signal.baseline_value}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">
                  Periode kini {signal.current_start} s.d. {signal.current_end}
                </dt>
                <dd className="font-medium">{signal.current_value}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Perubahan</dt>
                <dd className="font-medium">{signal.change}</dd>
              </div>
            </dl>
            {acknowledged ? (
              <p className="text-sm text-muted-foreground">
                Diakui: {acknowledged.reason ?? 'tanpa alasan tercatat'}.
              </p>
            ) : confirmingAck ? (
              <div className="flex flex-col gap-2">
                {ackError ? (
                  <Alert variant="destructive">
                    <AlertTitle>Pengakuan gagal</AlertTitle>
                    <AlertDescription>{ackError}</AlertDescription>
                  </Alert>
                ) : null}
                <div className="flex flex-col gap-1.5">
                  <Label htmlFor="signal-ack-reason">Alasan pengakuan</Label>
                  <Textarea
                    id="signal-ack-reason"
                    value={ackReason}
                    onChange={(event) => setAckReason(event.target.value)}
                    rows={2}
                    disabled={ackMutation.isPending}
                  />
                </div>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="destructive"
                    disabled={ackMutation.isPending}
                    onClick={handleAcknowledge}
                  >
                    Ya, akui
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => setConfirmingAck(false)}
                  >
                    Batal
                  </Button>
                </div>
              </div>
            ) : (
              <div>
                <Button type="button" variant="outline" onClick={() => setConfirmingAck(true)}>
                  Akui sinyal
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      ) : null}
    </main>
  )
}
