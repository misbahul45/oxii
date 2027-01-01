'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'

import { ApprovalApiError } from '../api/approval.api'
import { useApprovalsList, useSubmitApprovalDecisionMutation } from '../hooks/use-approval'
import {
  formatApprovalError,
  formatApprovalMoney,
  formatApprovalStatus,
  formatApprovalTimestamp,
  formatEvidenceLabel,
  formatEvidenceValue,
  formatOutcomeLabel,
  formatRiskLevel,
  isEffectiveExpired,
  isHighRiskItem,
  isReauthRequiredMessage,
  shortHash,
} from '../lib/approval-format'
import type { ApprovalRequestItem, ApprovalStatus } from '../schemas/approval.schema'
import { ApprovalNav } from './approval-nav'

const PAGE_SIZE = 20

const FILTER_OPTIONS: { value: ApprovalStatus | 'all'; label: string }[] = [
  { value: 'pending', label: 'Menunggu' },
  { value: 'approved', label: 'Disetujui' },
  { value: 'revision_requested', label: 'Perlu revisi' },
  { value: 'rejected', label: 'Ditolak' },
  { value: 'all', label: 'Semua' },
]

export function ApprovalPage() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState<ApprovalStatus | 'all'>('pending')
  const [offset, setOffset] = useState(0)
  const [dialogItem, setDialogItem] = useState<ApprovalRequestItem | null>(null)
  const [dialogDecision, setDialogDecision] = useState<'approved' | 'rejected'>('approved')
  const [reason, setReason] = useState('')
  const [riskAcknowledged, setRiskAcknowledged] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [reauthNeeded, setReauthNeeded] = useState(false)
  const [loggingOutForReauth, setLoggingOutForReauth] = useState(false)
  const retryKeyRef = useRef<{ fingerprint: string; key: string } | null>(null)

  const listQuery = useApprovalsList({
    status: statusFilter,
    limit: PAGE_SIZE,
    offset,
  })
  const decisionMutation = useSubmitApprovalDecisionMutation()

  const data = listQuery.data
  const items = data?.items ?? []
  const recentDecisions = data?.recent_decisions ?? []
  const total = data?.total ?? 0
  const pendingCount = data?.pending_count ?? 0
  const hasPrev = offset > 0
  const hasNext = offset + PAGE_SIZE < total
  const requiresReauthNotice =
    dialogItem !== null &&
    dialogDecision === 'approved' &&
    isHighRiskItem(
      dialogItem.risk_level,
      dialogItem.reauth_required,
      dialogItem.estimated_cost_amount,
      dialogItem.currency,
    )

  function closeDialog() {
    setDialogItem(null)
    setReason('')
    setRiskAcknowledged(false)
    setActionError(null)
    setReauthNeeded(false)
    retryKeyRef.current = null
  }

  function openDecisionDialog(item: ApprovalRequestItem, decision: 'approved' | 'rejected') {
    setDialogItem(item)
    setDialogDecision(decision)
    setReason('')
    setRiskAcknowledged(false)
    setActionError(null)
    setReauthNeeded(false)
    retryKeyRef.current = null
  }

  function resolveRetryKey(fingerprint: string): string {
    if (retryKeyRef.current?.fingerprint === fingerprint) {
      return retryKeyRef.current.key
    }
    const key = crypto.randomUUID()
    retryKeyRef.current = { fingerprint, key }
    return key
  }

  async function handleReauthRedirect() {
    setLoggingOutForReauth(true)
    try {
      const response = await fetch('/bff/auth/logout', {
        method: 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
      })
      if (!response.ok) {
        throw new Error('logout_failed')
      }
      queryClient.clear()
      router.replace('/login?next=%2Fapproval')
      router.refresh()
    } catch {
      setLoggingOutForReauth(false)
      setActionError(
        'Gagal mengakhiri sesi saat ini. Keluar dari menu akun lalu masuk kembali untuk verifikasi risiko tinggi.',
      )
    }
  }

  async function handleConfirmDecision() {
    if (!dialogItem) return
    if (requiresReauthNotice && !riskAcknowledged) {
      setActionError('Centang konfirmasi risiko tinggi sebelum menyetujui tindakan ini.')
      return
    }
    setActionError(null)
    setReauthNeeded(false)
    const payload = {
      approval_id: dialogItem.id,
      decision: dialogDecision,
      expected_version: dialogItem.version,
      payload_version: dialogItem.payload_version,
      payload_hash: dialogItem.payload_hash,
      policy_version: dialogItem.policy_version,
      reason: reason.trim() ? reason.trim() : undefined,
    }
    const idempotencyKey = resolveRetryKey(JSON.stringify(payload))
    try {
      const result = await decisionMutation.mutateAsync({
        input: payload,
        idempotencyKey,
      })
      if (statusFilter === 'pending' && items.length <= 1 && offset > 0) {
        setOffset(Math.max(0, offset - PAGE_SIZE))
      }
      toast.success(
        result.status === 'approved'
          ? `Keputusan disetujui (${formatOutcomeLabel(result.decision.outcome_status)}).`
          : 'Usulan ditolak dan tercatat dalam audit.',
      )
      closeDialog()
    } catch (error) {
      if (error instanceof ApprovalApiError) {
        if (error.status === 409) {
          retryKeyRef.current = null
          const refreshed = await listQuery.refetch()
          const updatedItem = refreshed.data?.items.find((row) => row.id === dialogItem.id) ?? null
          if (
            updatedItem &&
            updatedItem.status === 'pending' &&
            !isEffectiveExpired(
              updatedItem.created_at,
              updatedItem.expires_at,
              refreshed.dataUpdatedAt,
            )
          ) {
            setDialogItem(updatedItem)
          } else {
            setDialogItem(null)
          }
        }
        if (
          error.status === 403 &&
          (requiresReauthNotice || isReauthRequiredMessage(error.message))
        ) {
          setReauthNeeded(true)
        }
      }
      const message =
        error instanceof ApprovalApiError
          ? formatApprovalError(error.code, error.status, error.message)
          : 'Gagal menyimpan keputusan persetujuan.'
      setActionError(message)
      toast.error(message)
    }
  }

  const firstActionablePendingId =
    items.find((item) => {
      const expired = isEffectiveExpired(item.created_at, item.expires_at, listQuery.dataUpdatedAt)
      return item.status === 'pending' && !expired
    })?.id ?? null

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <h1 className="type-page-heading text-foreground">Persetujuan Tindakan</h1>
          <p className="text-sm text-muted-foreground">
            Tinjau payload, risiko, biaya, bukti, dan hash integritas sebelum mengonfirmasi usulan
            AI.
          </p>
        </div>
        <div
          role="status"
          aria-live="polite"
          className="flex items-center gap-2 rounded-md border border-border bg-card px-3 py-2"
        >
          <span className="text-sm text-muted-foreground">Menunggu tinjauan</span>
          <Badge variant={pendingCount > 0 ? 'default' : 'secondary'} data-testid="pending-count">
            {listQuery.isLoading || listQuery.isError ? '-' : pendingCount}
          </Badge>
        </div>
      </header>

      <ApprovalNav activeApprovalId={firstActionablePendingId} />

      <div role="group" aria-label="Filter status persetujuan" className="flex flex-wrap gap-2">
        {FILTER_OPTIONS.map((option) => (
          <Button
            key={option.value}
            type="button"
            size="sm"
            variant={statusFilter === option.value ? 'default' : 'outline'}
            aria-pressed={statusFilter === option.value}
            onClick={() => {
              setStatusFilter(option.value)
              setOffset(0)
            }}
          >
            {option.label}
          </Button>
        ))}
      </div>

      {listQuery.isLoading ? (
        <div role="status" aria-live="polite" className="flex flex-col gap-3">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : listQuery.isError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memuat antrian persetujuan</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {listQuery.error instanceof ApprovalApiError
                ? formatApprovalError(
                    listQuery.error.code,
                    listQuery.error.status,
                    listQuery.error.message,
                  )
                : 'Layanan persetujuan tidak dapat dijangkau saat ini.'}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="outline" size="sm" onClick={() => listQuery.refetch()}>
                Muat ulang
              </Button>
              {listQuery.error instanceof ApprovalApiError && listQuery.error.status === 401 ? (
                <Button variant="default" size="sm" asChild>
                  <Link href="/login?next=%2Fapproval">Masuk kembali</Link>
                </Button>
              ) : null}
            </div>
          </AlertDescription>
        </Alert>
      ) : items.length === 0 ? (
        <Card>
          <CardHeader>
            <h2 className="text-lg leading-none font-semibold tracking-tight">
              Tidak ada usulan pada filter ini
            </h2>
            <CardDescription>
              Semua usulan tindakan AI akan muncul di sini sebelum dieksekusi.
            </CardDescription>
          </CardHeader>
          {offset > 0 ? (
            <CardContent>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
              >
                Halaman sebelumnya
              </Button>
            </CardContent>
          ) : null}
        </Card>
      ) : (
        <section aria-label="Daftar kartu persetujuan" className="flex flex-col gap-4">
          {items.map((item) => {
            const highRisk = isHighRiskItem(
              item.risk_level,
              item.reauth_required,
              item.estimated_cost_amount,
              item.currency,
            )
            const isExpired = isEffectiveExpired(
              item.created_at,
              item.expires_at,
              listQuery.dataUpdatedAt,
            )
            const isActionable = item.status === 'pending' && !isExpired
            const evidenceEntries = Object.entries(item.evidence ?? {})
            return (
              <Card key={item.id}>
                <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-3">
                  <div className="flex flex-col gap-1">
                    <h2 className="text-base font-semibold text-foreground">{item.title}</h2>
                    <CardDescription>{item.summary}</CardDescription>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={highRisk ? 'destructive' : 'outline'}>
                      {formatRiskLevel(item.risk_level)}
                    </Badge>
                    <Badge variant={isActionable ? 'default' : 'secondary'}>
                      {isExpired && item.status === 'pending'
                        ? 'Kedaluwarsa'
                        : formatApprovalStatus(item.status)}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="flex flex-col gap-4">
                  <dl className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
                    <div>
                      <dt className="text-xs text-muted-foreground">Estimasi biaya</dt>
                      <dd className="font-medium text-foreground">
                        {formatApprovalMoney(item.estimated_cost_amount, item.currency)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-muted-foreground">Versi payload & kebijakan</dt>
                      <dd className="font-medium text-foreground">
                        v{item.payload_version} · {item.policy_version}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-muted-foreground">Integritas payload</dt>
                      <dd className="font-mono text-xs text-foreground">
                        {shortHash(item.payload_hash)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-muted-foreground">Berlaku hingga</dt>
                      <dd className="font-medium text-foreground">
                        <time dateTime={item.expires_at}>
                          {formatApprovalTimestamp(item.expires_at)}
                        </time>
                      </dd>
                    </div>
                  </dl>

                  {evidenceEntries.length > 0 ? (
                    <div className="rounded-md border border-border p-3 text-xs">
                      <p className="mb-1 font-medium text-foreground">Bukti pendukung</p>
                      <dl className="flex flex-wrap gap-x-4 gap-y-1 text-muted-foreground">
                        {evidenceEntries.map(([key, value]) => (
                          <div key={key} className="flex gap-1">
                            <dt className="font-medium text-foreground">
                              {formatEvidenceLabel(key)}:
                            </dt>
                            <dd>{formatEvidenceValue(value)}</dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  ) : null}

                  <div className="flex flex-col gap-1.5">
                    <p className="text-xs font-medium text-foreground">
                      Isi payload yang akan dijalankan
                    </p>
                    <pre className="overflow-x-auto rounded-md border border-border bg-muted/40 p-3 font-mono text-xs text-foreground">
                      {JSON.stringify(item.payload, null, 2)}
                    </pre>
                  </div>

                  {isActionable ? (
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        size="sm"
                        onClick={() => openDecisionDialog(item, 'approved')}
                      >
                        Konfirmasi & Setujui
                      </Button>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => openDecisionDialog(item, 'rejected')}
                      >
                        Tolak
                      </Button>
                      <Button variant="ghost" size="sm" asChild>
                        <Link href={`/approvals/${encodeURIComponent(item.id)}/revision`}>
                          Minta Revisi
                        </Link>
                      </Button>
                    </div>
                  ) : isExpired && item.status === 'pending' ? (
                    <p className="text-xs text-destructive">
                      Usulan ini telah kedaluwarsa dan tidak dapat dikonfirmasi lagi.
                    </p>
                  ) : item.last_reason ? (
                    <p className="text-xs text-muted-foreground">Catatan: {item.last_reason}</p>
                  ) : null}
                </CardContent>
              </Card>
            )
          })}

          {total > PAGE_SIZE || offset > 0 ? (
            <div className="flex items-center justify-between border-t border-border pt-3">
              <span className="text-xs text-muted-foreground">
                Menampilkan {offset + 1}–{offset + items.length} dari {total} usulan
              </span>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={!hasPrev}
                  onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
                >
                  Sebelumnya
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={!hasNext}
                  onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
                >
                  Berikutnya
                </Button>
              </div>
            </div>
          ) : null}
        </section>
      )}

      {recentDecisions.length > 0 ? (
        <Card>
          <CardHeader>
            <h2 className="text-lg leading-none font-semibold tracking-tight">
              Riwayat keputusan terbaru
            </h2>
            <CardDescription>
              Catatan audit keputusan terakhir beserta versi payload dan status hasil.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-2 text-sm">
            {recentDecisions.map((dec) => (
              <div
                key={dec.id}
                className="flex flex-wrap items-start justify-between gap-2 border-b border-border pb-3 last:border-b-0 last:pb-0"
              >
                <div className="flex min-w-0 flex-1 flex-col gap-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="outline">{formatApprovalStatus(dec.decision)}</Badge>
                    <span className="font-medium text-foreground">
                      {dec.proposal_title ?? 'Usulan tindakan'}
                    </span>
                    <span className="text-muted-foreground">v{dec.payload_version}</span>
                    <span className="text-xs text-muted-foreground">
                      {formatOutcomeLabel(dec.outcome_status)}
                    </span>
                  </div>
                  {dec.reason ? (
                    <p className="text-xs text-muted-foreground">Alasan: {dec.reason}</p>
                  ) : null}
                </div>
                <time dateTime={dec.decided_at} className="shrink-0 text-xs text-muted-foreground">
                  {formatApprovalTimestamp(dec.decided_at)}
                </time>
              </div>
            ))}
          </CardContent>
        </Card>
      ) : null}

      <Dialog
        open={dialogItem !== null}
        onOpenChange={(open) => {
          if (!open) closeDialog()
        }}
      >
        <DialogContent className="oxii-shell">
          <DialogHeader>
            <DialogTitle>
              {dialogDecision === 'approved'
                ? 'Konfirmasi persetujuan payload'
                : 'Tolak usulan tindakan'}
            </DialogTitle>
            <DialogDescription>
              Keputusan terikat pada versi payload v{dialogItem?.payload_version ?? 1} dan hash{' '}
              {dialogItem ? shortHash(dialogItem.payload_hash) : ''}.
            </DialogDescription>
          </DialogHeader>

          {requiresReauthNotice ? (
            <div className="flex items-start gap-3 rounded-md border border-destructive/40 bg-destructive/5 p-3">
              <Checkbox
                id="risk-confirm"
                checked={riskAcknowledged}
                onCheckedChange={(checked) => setRiskAcknowledged(checked === true)}
              />
              <Label htmlFor="risk-confirm" className="text-sm leading-snug">
                Saya memahami risiko tinggi tindakan ini. Server akan memverifikasi kesegaran sesi
                autentikasi saya secara otomatis.
              </Label>
            </div>
          ) : null}

          <div className="flex flex-col gap-2">
            <Label htmlFor="decision-reason">Catatan keputusan (opsional)</Label>
            <Textarea
              id="decision-reason"
              rows={2}
              maxLength={500}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Tambahkan alasan keputusan untuk jejak audit"
            />
          </div>

          {actionError ? (
            <Alert variant="destructive" role="alert">
              <AlertDescription className="flex flex-col gap-2">
                <span>{actionError}</span>
                {reauthNeeded ? (
                  <div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={loggingOutForReauth}
                      onClick={handleReauthRedirect}
                    >
                      {loggingOutForReauth
                        ? 'Mengakhiri sesi...'
                        : 'Keluar & masuk kembali untuk verifikasi'}
                    </Button>
                  </div>
                ) : null}
              </AlertDescription>
            </Alert>
          ) : null}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={closeDialog}
              disabled={decisionMutation.isPending}
            >
              Batal
            </Button>
            <Button
              type="button"
              variant={dialogDecision === 'rejected' ? 'destructive' : 'default'}
              onClick={handleConfirmDecision}
              disabled={decisionMutation.isPending}
            >
              {decisionMutation.isPending
                ? 'Memproses...'
                : dialogDecision === 'approved'
                  ? 'Konfirmasi Setuju'
                  : 'Konfirmasi Tolak'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </main>
  )
}
