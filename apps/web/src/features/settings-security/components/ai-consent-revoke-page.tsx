'use client'

import Link from 'next/link'
import { useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Loader2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'

import { ConsentApiError } from '../api/settings-security.api'
import {
  useConsentEnforcement,
  useConsentOverview,
  useGrantOptionalConsent,
  useIdempotencyKeyStore,
  useRevokeAiConsent,
} from '../hooks/use-settings-security'
import {
  formatActorRole,
  formatConsentError,
  formatConsentTimestamp,
  formatEventLabel,
  formatPurposeCopy,
} from '../lib/consent-format'
import type { ConsentMutation } from '../schemas/settings-security.schema'
import { SettingsHeader } from './settings-header'

type AiPurpose = 'optional_ai_processing' | 'optional_ai_training'

export function AiConsentRevokePage() {
  const [selectedPurpose, setSelectedPurpose] = useState<AiPurpose>('optional_ai_processing')
  const [reason, setReason] = useState('')
  const [submitError, setSubmitError] = useState<ConsentApiError | Error | null>(null)
  const [receipt, setReceipt] = useState<ConsentMutation | null>(null)

  const { getKey, clearKey } = useIdempotencyKeyStore()
  const overviewQuery = useConsentOverview(25)
  const enforcementQuery = useConsentEnforcement(selectedPurpose, true)
  const revokeAiMutation = useRevokeAiConsent()
  const grantMutation = useGrantOptionalConsent()

  const overview = overviewQuery.data
  const currentItem = overview?.items.find((item) => item.purpose === selectedPurpose)
  const currentCopy = currentItem
    ? formatPurposeCopy(currentItem.purpose, {
        label: currentItem.label,
        description: currentItem.description,
        consequence: currentItem.consequence,
      })
    : null
  const enforcement = enforcementQuery.data
  const canManage = overview?.can_manage_consent ?? false
  const isBusy = revokeAiMutation.isPending || grantMutation.isPending
  const isRevoked = enforcement?.decision === 'revoked' || currentItem?.decision === 'revoked'
  const formattedSubmitError = submitError ? formatConsentError(submitError) : null

  async function refreshState() {
    await Promise.all([overviewQuery.refetch(), enforcementQuery.refetch()])
  }

  async function handleRevoke() {
    if (!currentItem || !currentCopy) return
    setSubmitError(null)
    const trimmed = reason.trim()
    const payloadReason = trimmed.length > 0 ? trimmed : null
    const signature = JSON.stringify([
      'ai_revoke',
      selectedPurpose,
      currentItem.version,
      currentItem.policy_version,
      payloadReason,
    ])
    const key = getKey(signature)

    try {
      const response = await revokeAiMutation.mutateAsync({
        idempotencyKey: key,
        body: {
          purpose: selectedPurpose,
          expected_version: currentItem.version,
          policy_version: currentItem.policy_version,
          reason: payloadReason,
        },
      })
      clearKey(signature)
      setReceipt(response.data)
      setReason('')
      await refreshState()
      toast.success(`Izin ${currentCopy.label} dicabut`)
    } catch (error) {
      setSubmitError(error instanceof Error ? error : new Error('Gagal mencabut izin AI.'))
    }
  }

  async function handleRestore() {
    if (!currentItem || !currentCopy) return
    setSubmitError(null)
    const signature = JSON.stringify([
      'ai_grant',
      selectedPurpose,
      currentItem.version,
      currentItem.policy_version,
    ])
    const key = getKey(signature)
    try {
      const response = await grantMutation.mutateAsync({
        purpose: selectedPurpose,
        idempotencyKey: key,
        body: {
          expected_version: currentItem.version,
          policy_version: currentItem.policy_version,
          reason: null,
        },
      })
      clearKey(signature)
      setReceipt(response.data)
      await refreshState()
      toast.success(`Izin ${currentCopy.label} dipulihkan`)
    } catch (error) {
      setSubmitError(error instanceof Error ? error : new Error('Gagal memulihkan izin AI.'))
    }
  }

  return (
    <div className="oxii-shell flex min-h-screen flex-col bg-background">
      <SettingsHeader />

      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
        <div className="space-y-2 border-b border-border pb-6">
          <Link
            href="/settings/privacy"
            className="inline-flex min-h-7 items-center gap-1.5 rounded-md py-1 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-4" aria-hidden="true" />
            Kembali ke Privasi & Persetujuan Data
          </Link>
          <h1 className="type-page-heading">Cabut Izin Pemrosesan AI Opsional</h1>
          <p className="text-sm text-muted-foreground">
            Hentikan pemrosesan AI opsional berikutnya untuk bisnis ini dan verifikasi status
            terbaru secara langsung.
          </p>
        </div>

        {overviewQuery.isLoading || enforcementQuery.isLoading ? (
          <div role="status" className="flex flex-col items-center justify-center gap-3 py-16">
            <Loader2 className="size-6 animate-spin text-muted-foreground" aria-hidden="true" />
            <p className="text-sm text-muted-foreground">Memeriksa status izin AI…</p>
          </div>
        ) : overviewQuery.isError ||
          enforcementQuery.isError ||
          !currentItem ||
          !currentCopy ||
          !enforcement ? (
          <div
            role="alert"
            className="flex flex-col gap-3 rounded-lg bg-red-50 px-5 py-4 text-sm text-red-900 sm:flex-row sm:items-center sm:justify-between dark:bg-red-950/50 dark:text-red-100"
          >
            <div className="flex items-start gap-2.5">
              <ShieldAlert
                className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                aria-hidden="true"
              />
              <div>
                <p className="font-medium">Gagal memuat status izin AI</p>
                <p className="mt-0.5">
                  {overviewQuery.isError
                    ? formatConsentError(overviewQuery.error).message
                    : enforcementQuery.isError
                      ? formatConsentError(enforcementQuery.error).message
                      : 'Status izin saat ini tidak tersedia.'}
                </p>
              </div>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 shrink-0 rounded-lg"
              onClick={() => void refreshState()}
            >
              Coba lagi
            </Button>
          </div>
        ) : (
          <>
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="text-lg">Status penegakan langsung</CardTitle>
                  <span
                    data-testid="ai-gate-badge"
                    className={
                      enforcement.allowed === false
                        ? 'inline-flex items-center gap-1.5 text-sm font-medium text-red-700 dark:text-red-300'
                        : 'inline-flex items-center gap-1.5 text-sm font-medium text-emerald-800 dark:text-emerald-300'
                    }
                  >
                    <span
                      aria-hidden="true"
                      className={
                        enforcement.allowed === false
                          ? 'size-2 rounded-full bg-red-600 dark:bg-red-400'
                          : 'size-2 rounded-full bg-emerald-600 dark:bg-emerald-400'
                      }
                    />
                    {enforcement.allowed === false ? 'Diblokir (Dicabut)' : 'Diizinkan'}
                  </span>
                </div>
                <CardDescription>
                  Dibaca langsung dari basis data untuk bisnis aktif Anda.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="ai-purpose-select">Tujuan pemrosesan AI</Label>
                  <Select
                    value={selectedPurpose}
                    onValueChange={(value) => {
                      setSelectedPurpose(value as AiPurpose)
                      setReason('')
                      setSubmitError(null)
                      setReceipt(null)
                    }}
                  >
                    <SelectTrigger
                      id="ai-purpose-select"
                      className="w-full data-[size=default]:h-9"
                    >
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="oxii-shell">
                      <SelectItem value="optional_ai_processing">Pemrosesan AI opsional</SelectItem>
                      <SelectItem value="optional_ai_training">
                        Peningkatan model AI opsional
                      </SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <dl className="grid grid-cols-1 gap-4 border-y border-border py-4 text-sm sm:grid-cols-3 sm:divide-x sm:divide-border">
                  <div className="sm:pr-4">
                    <dt className="text-xs text-muted-foreground">Keputusan saat ini</dt>
                    <dd className="mt-0.5 font-semibold text-foreground">
                      {currentItem.decision === 'revoked' ? 'Dicabut' : 'Diizinkan'}
                    </dd>
                  </div>
                  <div className="sm:px-4">
                    <dt className="text-xs text-muted-foreground">Versi catatan</dt>
                    <dd className="mt-0.5 font-mono font-semibold text-foreground tabular-nums">
                      v{currentItem.version}
                    </dd>
                  </div>
                  <div className="sm:pl-4">
                    <dt className="text-xs text-muted-foreground">Versi kebijakan</dt>
                    <dd className="mt-0.5 font-mono font-semibold text-foreground">
                      {currentItem.policy_version}
                    </dd>
                  </div>
                </dl>

                <div className="flex items-start gap-2.5 text-sm text-muted-foreground">
                  {enforcement.allowed === false ? (
                    <ShieldAlert
                      aria-hidden="true"
                      className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                    />
                  ) : (
                    <ShieldCheck
                      aria-hidden="true"
                      className="mt-0.5 size-4 shrink-0 text-emerald-700 dark:text-emerald-300"
                    />
                  )}
                  <p>
                    {enforcement.allowed === false
                      ? `Pemrosesan opsional dihentikan (${formatConsentTimestamp(enforcement.withdrawn_at, 'Belum dicabut')}).`
                      : currentCopy.consequence}
                  </p>
                </div>

                {!canManage && (
                  <div
                    role="status"
                    className="flex items-start gap-2.5 rounded-lg bg-muted px-4 py-3 text-sm text-foreground"
                  >
                    <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                    <p>
                      Akses baca-saja. Peran Anda ({formatActorRole(overview?.actor_role)}) tidak
                      dapat mencabut izin pemrosesan AI opsional.
                    </p>
                  </div>
                )}

                {!isRevoked && (
                  <div className="space-y-1.5">
                    <Label htmlFor="ai-revoke-reason">Alasan (opsional)</Label>
                    <Textarea
                      id="ai-revoke-reason"
                      value={reason}
                      onChange={(event) => setReason(event.target.value)}
                      placeholder="Catatan opsional yang disimpan dalam riwayat persetujuan"
                      maxLength={500}
                      rows={3}
                    />
                    <p className="text-xs text-muted-foreground">{reason.length}/500 karakter</p>
                  </div>
                )}

                {formattedSubmitError && (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
                  >
                    <AlertTriangle
                      aria-hidden="true"
                      className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                    />
                    <div className="space-y-2">
                      <p className="font-medium">{formattedSubmitError.title}</p>
                      <p>{formattedSubmitError.message}</p>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="h-8 rounded-lg"
                        onClick={() => void refreshState()}
                      >
                        Muat ulang status
                      </Button>
                    </div>
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-end gap-2.5 pt-2">
                  <Button asChild variant="outline" className="h-9 rounded-lg">
                    <Link href="/settings/privacy">Batal</Link>
                  </Button>
                  {isRevoked ? (
                    <Button
                      type="button"
                      className="h-9 rounded-lg"
                      disabled={!canManage || isBusy}
                      onClick={() => void handleRestore()}
                    >
                      {isBusy && (
                        <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                      )}
                      Pulihkan izin AI
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      className="h-9 rounded-lg bg-red-700 text-white hover:bg-red-800 dark:bg-red-600 dark:hover:bg-red-700"
                      disabled={!canManage || isBusy}
                      onClick={() => void handleRevoke()}
                    >
                      {isBusy && (
                        <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                      )}
                      Cabut izin AI
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>

            {receipt && (
              <div
                data-testid="ai-consent-receipt"
                className="flex items-start gap-2.5 rounded-lg bg-emerald-50 px-5 py-4 text-sm text-emerald-950 dark:bg-emerald-950/40 dark:text-emerald-100"
              >
                <CheckCircle2
                  aria-hidden="true"
                  className="mt-0.5 size-4 shrink-0 text-emerald-700 dark:text-emerald-300"
                />
                <div className="space-y-1 text-xs">
                  <p className="text-sm font-medium">Keputusan tersimpan dan terverifikasi</p>
                  <p>
                    Status:{' '}
                    <span className="font-semibold">
                      {receipt.decision === 'revoked' ? 'Dicabut' : 'Diizinkan'}
                    </span>{' '}
                    · Versi <span className="font-mono">v{receipt.version}</span> · Kebijakan{' '}
                    <span className="font-mono">{receipt.policy_version}</span>
                  </p>
                  <p>{formatEventLabel(receipt.event_name)}</p>
                  <p
                    className="font-mono break-all"
                    data-testid="ai-receipt-correlation-id"
                    data-correlation-id={receipt.correlation_id}
                  >
                    ID korelasi: {receipt.correlation_id}
                  </p>
                </div>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  )
}
