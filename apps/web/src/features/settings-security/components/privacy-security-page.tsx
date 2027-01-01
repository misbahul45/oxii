'use client'

import Link from 'next/link'
import { useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  History,
  Loader2,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { toast } from 'sonner'

import { PageHeader } from '@/components/shared/page-header'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'

import { ConsentApiError, lookupConsentRequest } from '../api/settings-security.api'
import {
  useConsentEnforcement,
  useConsentOverview,
  useGrantOptionalConsent,
  useIdempotencyKeyStore,
  useRevokeOptionalConsent,
} from '../hooks/use-settings-security'
import {
  formatActorRole,
  formatConsentError,
  formatConsentTimestamp,
  formatEventLabel,
  formatPurposeCopy,
} from '../lib/consent-format'
import type { ConsentHistoryItem, ConsentItem } from '../schemas/settings-security.schema'
import { SettingsHeader } from './settings-header'

type PendingDialog = {
  item: ConsentItem
  mode: 'revoke' | 'grant'
}

const REQUEST_ID_FORMAT = /^[A-Za-z0-9_-]{8,128}$/

function decisionLabel(decision: 'granted' | 'revoked'): string {
  return decision === 'revoked' ? 'Dicabut' : 'Diizinkan'
}

export function PrivacySecurityPage() {
  const [activeTab, setActiveTab] = useState<'controls' | 'history'>('controls')
  const [dialog, setDialog] = useState<PendingDialog | null>(null)
  const [reason, setReason] = useState('')
  const [dialogError, setDialogError] = useState<ConsentApiError | Error | null>(null)
  const [lookupInput, setLookupInput] = useState('')
  const [lookupPending, setLookupPending] = useState(false)
  const [lookupError, setLookupError] = useState<string | null>(null)
  const [lookupResult, setLookupResult] = useState<{
    searched: boolean
    found: boolean
    record: ConsentHistoryItem | null
  }>({ searched: false, found: false, record: null })

  const { getKey, clearKey } = useIdempotencyKeyStore()
  const overviewQuery = useConsentOverview(50)
  const aiGateQuery = useConsentEnforcement('optional_ai_processing', true)
  const revokeMutation = useRevokeOptionalConsent()
  const grantMutation = useGrantOptionalConsent()

  const overview = overviewQuery.data
  const items = overview?.items ?? []
  const history = overview?.history ?? []
  const processingItems = items.filter((item) => item.category === 'optional_processing')
  const aiItems = items.filter((item) => item.category === 'optional_ai')
  const grantedCount = items.filter((item) => item.decision === 'granted').length
  const revokedCount = items.filter((item) => item.decision === 'revoked').length
  const canManage = overview?.can_manage_consent ?? false
  const isMutating = revokeMutation.isPending || grantMutation.isPending
  const dialogCopy = dialog
    ? formatPurposeCopy(dialog.item.purpose, {
        label: dialog.item.label,
        description: dialog.item.description,
        consequence: dialog.item.consequence,
      })
    : null
  const formattedDialogError = dialogError ? formatConsentError(dialogError) : null

  function openDialog(item: ConsentItem, mode: 'revoke' | 'grant') {
    setDialog({ item, mode })
    setReason('')
    setDialogError(null)
  }

  function closeDialog() {
    if (isMutating) return
    setDialog(null)
    setReason('')
    setDialogError(null)
  }

  async function refreshAll() {
    await Promise.all([overviewQuery.refetch(), aiGateQuery.refetch()])
  }

  async function handleConfirm() {
    if (!dialog) return
    setDialogError(null)
    const copy = formatPurposeCopy(dialog.item.purpose, {
      label: dialog.item.label,
      description: dialog.item.description,
      consequence: dialog.item.consequence,
    })
    const trimmedReason = reason.trim()
    const payloadReason = trimmedReason.length > 0 ? trimmedReason : null
    const signature = JSON.stringify([
      dialog.mode,
      dialog.item.purpose,
      dialog.item.version,
      dialog.item.policy_version,
      payloadReason,
    ])
    const idempotencyKey = getKey(signature)

    try {
      if (dialog.mode === 'revoke') {
        await revokeMutation.mutateAsync({
          idempotencyKey,
          body: {
            purpose: dialog.item.purpose,
            expected_version: dialog.item.version,
            policy_version: dialog.item.policy_version,
            reason: payloadReason,
          },
        })
        toast.success(`Izin ${copy.label} dicabut`)
      } else {
        await grantMutation.mutateAsync({
          purpose: dialog.item.purpose,
          idempotencyKey,
          body: {
            expected_version: dialog.item.version,
            policy_version: dialog.item.policy_version,
            reason: payloadReason,
          },
        })
        toast.success(`Izin ${copy.label} dipulihkan`)
      }
      clearKey(signature)
      await refreshAll()
      setDialog(null)
      setReason('')
    } catch (error) {
      setDialogError(
        error instanceof Error ? error : new Error('Gagal menyimpan keputusan persetujuan.'),
      )
    }
  }

  async function handleLookupSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = lookupInput.trim()
    setLookupError(null)
    if (!REQUEST_ID_FORMAT.test(trimmed)) {
      setLookupResult({ searched: false, found: false, record: null })
      setLookupError('Masukkan ID permintaan yang valid (8 hingga 128 huruf, angka, - atau _).')
      return
    }
    setLookupPending(true)
    try {
      const result = await lookupConsentRequest(trimmed)
      setLookupResult({ searched: true, found: result.found, record: result.record })
    } catch (error) {
      setLookupResult({ searched: false, found: false, record: null })
      setLookupError(formatConsentError(error).message)
    } finally {
      setLookupPending(false)
    }
  }

  async function handleCopy(value: string) {
    try {
      await navigator.clipboard.writeText(value)
      toast.success('ID permintaan disalin')
    } catch {
      toast.error('Akses papan klip tidak tersedia')
    }
  }

  function renderConsentRow(item: ConsentItem) {
    const isRevoked = item.decision === 'revoked'
    const copy = formatPurposeCopy(item.purpose, {
      label: item.label,
      description: item.description,
      consequence: item.consequence,
    })
    return (
      <div
        key={item.purpose}
        data-testid={`consent-row-${item.purpose}`}
        className="flex flex-col gap-4 py-4 first:pt-0 last:pb-0 sm:flex-row sm:items-start sm:justify-between"
      >
        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <h3 className="text-base font-semibold text-foreground">{copy.label}</h3>
            <span
              data-testid={`consent-status-${item.purpose}`}
              className={
                isRevoked
                  ? 'inline-flex items-center gap-1.5 text-xs font-medium text-red-700 dark:text-red-300'
                  : 'inline-flex items-center gap-1.5 text-xs font-medium text-emerald-800 dark:text-emerald-300'
              }
            >
              <span
                aria-hidden="true"
                className={
                  isRevoked
                    ? 'size-1.5 rounded-full bg-red-600 dark:bg-red-400'
                    : 'size-1.5 rounded-full bg-emerald-600 dark:bg-emerald-400'
                }
              />
              {decisionLabel(item.decision)}
            </span>
            <span
              className="font-mono text-xs text-muted-foreground tabular-nums"
              data-testid={`consent-version-${item.purpose}`}
            >
              v{item.version}
            </span>
            <span className="font-mono text-xs text-muted-foreground">
              Kebijakan {item.policy_version}
            </span>
          </div>
          <p className="text-sm text-muted-foreground">{copy.description}</p>
          <p className="text-xs text-muted-foreground">
            {isRevoked
              ? `Dicabut ${formatConsentTimestamp(item.withdrawn_at)}`
              : `Diperbarui ${formatConsentTimestamp(item.decided_at)}`}
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2 sm:justify-end">
          {item.purpose === 'optional_ai_processing' && (
            <Button asChild variant="outline" size="sm" className="h-9 rounded-lg px-3.5">
              <Link href="/settings/consent/revoke">Alur izin AI</Link>
            </Button>
          )}
          {isRevoked ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 rounded-lg px-4"
              disabled={!canManage}
              onClick={() => openDialog(item, 'grant')}
            >
              Pulihkan izin
            </Button>
          ) : (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 rounded-lg border-red-700/40 px-4 text-red-700 hover:bg-red-50 hover:text-red-800 dark:border-red-500/50 dark:text-red-300 dark:hover:bg-red-950/60"
              disabled={!canManage}
              onClick={() => openDialog(item, 'revoke')}
            >
              Cabut izin
            </Button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="oxii-shell flex min-h-screen flex-col bg-background">
      <SettingsHeader />

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
        <PageHeader
          title="Privasi & Persetujuan Data"
          description="Tinjau dan cabut izin pemrosesan opsional dengan catatan audit permanen dan pemeriksaan penegakan langsung."
          actions={
            <>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-9 rounded-lg px-4"
                onClick={() => void refreshAll()}
                disabled={overviewQuery.isFetching || aiGateQuery.isFetching}
              >
                <RefreshCw
                  aria-hidden="true"
                  className={
                    overviewQuery.isFetching || aiGateQuery.isFetching
                      ? 'mr-2 size-4 animate-spin'
                      : 'mr-2 size-4'
                  }
                />
                Muat ulang
              </Button>
              <Button asChild size="sm" className="h-9 rounded-lg px-4">
                <Link href="/settings/consent/revoke">
                  <Sparkles aria-hidden="true" className="mr-2 size-4" />
                  Cabut izin AI
                </Link>
              </Button>
            </>
          }
        />

        {overviewQuery.isLoading ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 py-16">
            <Loader2 className="size-6 animate-spin text-muted-foreground" aria-hidden="true" />
            <p className="text-sm text-muted-foreground">Memuat kontrol persetujuan…</p>
          </div>
        ) : overviewQuery.isError ? (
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
                <p className="font-medium">Gagal memuat kontrol privasi</p>
                <p className="mt-0.5">{formatConsentError(overviewQuery.error).message}</p>
              </div>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 shrink-0 rounded-lg"
              onClick={() => void refreshAll()}
            >
              Coba lagi
            </Button>
          </div>
        ) : (
          <>
            {!canManage && (
              <div
                role="status"
                className="flex items-start gap-2.5 rounded-lg bg-muted px-4 py-3 text-sm text-foreground"
              >
                <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <p>
                  Akses baca-saja. Peran Anda saat ini adalah{' '}
                  <span className="font-semibold">{formatActorRole(overview?.actor_role)}</span>.
                  Hanya pemilik bisnis yang berwenang mengubah izin pemrosesan.
                </p>
              </div>
            )}

            <dl
              aria-label="Ringkasan persetujuan"
              className="grid grid-cols-2 gap-y-4 border-y border-border py-4 lg:grid-cols-4 lg:divide-x lg:divide-border"
            >
              <div className="lg:pr-6">
                <dt className="text-xs text-muted-foreground">Diizinkan</dt>
                <dd className="mt-1 font-sans text-2xl font-semibold text-foreground tabular-nums">
                  {grantedCount}
                </dd>
              </div>
              <div className="lg:px-6">
                <dt className="text-xs text-muted-foreground">Dicabut</dt>
                <dd className="mt-1 font-sans text-2xl font-semibold text-foreground tabular-nums">
                  {revokedCount}
                </dd>
              </div>
              <div className="lg:px-6" data-testid="ai-gate-kpi">
                <dt className="text-xs text-muted-foreground">Gerbang pemrosesan AI</dt>
                <dd className="mt-1 flex items-center gap-1.5 font-sans text-lg font-semibold text-foreground">
                  {aiGateQuery.isLoading ? (
                    <>
                      <Loader2
                        aria-hidden="true"
                        className="size-4 animate-spin text-muted-foreground"
                      />
                      <span className="text-muted-foreground">Memeriksa…</span>
                    </>
                  ) : aiGateQuery.isError || !aiGateQuery.data ? (
                    <>
                      <AlertTriangle
                        aria-hidden="true"
                        className="size-4 text-red-700 dark:text-red-300"
                      />
                      <span className="text-red-700 dark:text-red-300">Tidak tersedia</span>
                    </>
                  ) : aiGateQuery.data.allowed === false ? (
                    <>
                      <ShieldAlert
                        aria-hidden="true"
                        className="size-4 text-red-700 dark:text-red-300"
                      />
                      <span className="text-red-700 dark:text-red-300">Diblokir</span>
                    </>
                  ) : (
                    <>
                      <ShieldCheck
                        aria-hidden="true"
                        className="size-4 text-emerald-700 dark:text-emerald-300"
                      />
                      <span className="text-emerald-800 dark:text-emerald-300">Diizinkan</span>
                    </>
                  )}
                </dd>
              </div>
              <div className="lg:pl-6">
                <dt className="text-xs text-muted-foreground">Versi kebijakan</dt>
                <dd className="mt-1 font-mono text-lg font-semibold text-foreground tabular-nums">
                  {overview?.policy_version}
                </dd>
              </div>
            </dl>

            <Tabs
              value={activeTab}
              onValueChange={(value) => setActiveTab(value as 'controls' | 'history')}
              className="space-y-4"
            >
              <TabsList className="grid w-full grid-cols-2 rounded-lg bg-muted p-1 group-data-horizontal/tabs:h-auto sm:inline-flex sm:w-auto sm:self-start">
                <TabsTrigger
                  value="controls"
                  className="h-9 rounded-md px-4 text-muted-foreground after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  Kontrol izin
                </TabsTrigger>
                <TabsTrigger
                  value="history"
                  className="h-9 rounded-md px-4 text-muted-foreground after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  <History aria-hidden="true" className="mr-1.5 size-4" />
                  Riwayat audit
                </TabsTrigger>
              </TabsList>

              <TabsContent value="controls" className="space-y-5">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Pemrosesan opsional</CardTitle>
                    <CardDescription>
                      Kontrol analitik agregat, telemetri produk, dan wawasan pemasaran opsional.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="divide-y divide-border">
                    {processingItems.map(renderConsentRow)}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Pemrosesan AI opsional</CardTitle>
                    <CardDescription>
                      Pencabutan izin AI langsung menghentikan permintaan pemrosesan AI opsional
                      berikutnya.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="divide-y divide-border">
                    {aiItems.map(renderConsentRow)}
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="history" className="space-y-5">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Periksa hasil permintaan</CardTitle>
                    <CardDescription>
                      Bila koneksi terputus saat mencabut izin, verifikasi ID permintaan sebelum
                      mencoba lagi.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <form
                      onSubmit={(event) => void handleLookupSubmit(event)}
                      className="flex flex-col gap-3 sm:flex-row sm:items-end"
                    >
                      <div className="flex-1 space-y-1.5">
                        <Label htmlFor="lookup-request-id">ID permintaan</Label>
                        <Input
                          id="lookup-request-id"
                          value={lookupInput}
                          onChange={(event) => setLookupInput(event.target.value)}
                          placeholder="Masukkan ID korelasi atau permintaan"
                          className="h-9 font-mono text-sm"
                        />
                      </div>
                      <Button
                        type="submit"
                        size="lg"
                        className="h-9 rounded-lg px-4"
                        disabled={lookupPending}
                      >
                        {lookupPending ? (
                          <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                        ) : (
                          <Search aria-hidden="true" className="mr-2 size-4" />
                        )}
                        Periksa ID
                      </Button>
                    </form>

                    {lookupError && (
                      <div
                        role="alert"
                        className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
                      >
                        {lookupError}
                      </div>
                    )}

                    {lookupResult.searched && !lookupResult.found && (
                      <div className="rounded-lg bg-muted px-4 py-3 text-sm text-foreground">
                        Tidak ditemukan catatan persetujuan untuk ID permintaan tersebut.
                      </div>
                    )}

                    {lookupResult.searched && lookupResult.record && (
                      <div className="flex items-start gap-2.5 rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-950 dark:bg-emerald-950/40 dark:text-emerald-100">
                        <CheckCircle2
                          aria-hidden="true"
                          className="mt-0.5 size-4 shrink-0 text-emerald-700 dark:text-emerald-300"
                        />
                        <div className="space-y-1 text-xs">
                          <p className="text-sm font-medium">Catatan ditemukan</p>
                          <p>
                            {
                              formatPurposeCopy(lookupResult.record.purpose, {
                                label: lookupResult.record.purpose_label,
                              }).label
                            }
                            :{' '}
                            <span className="font-semibold">
                              {decisionLabel(lookupResult.record.decision)}
                            </span>{' '}
                            (v{lookupResult.record.version}, kebijakan{' '}
                            {lookupResult.record.policy_version}).
                          </p>
                          <p>
                            {formatEventLabel(lookupResult.record.event_name)} ·{' '}
                            <span className="font-mono break-all">
                              {lookupResult.record.correlation_id}
                            </span>
                          </p>
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Buku besar keputusan persetujuan</CardTitle>
                    <CardDescription>
                      Setiap pencabutan dan pemulihan mencatat tujuan, versi kebijakan, dan ID
                      korelasi secara permanen.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    {history.length === 0 ? (
                      <p className="py-8 text-center text-sm text-muted-foreground">
                        Belum ada perubahan persetujuan yang tercatat. Pengaturan bawaan aktif pada
                        versi 1.
                      </p>
                    ) : (
                      <div className="divide-y divide-border" data-testid="consent-history-list">
                        {history.map((entry) => {
                          const entryCopy = formatPurposeCopy(entry.purpose, {
                            label: entry.purpose_label,
                          })
                          return (
                            <div
                              key={entry.consent_id}
                              data-testid="consent-history-entry"
                              data-correlation-id={entry.correlation_id}
                              className="flex flex-col gap-2 py-4 first:pt-0 last:pb-0"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                                  <span className="font-semibold text-foreground">
                                    {entryCopy.label}
                                  </span>
                                  <span
                                    className={
                                      entry.decision === 'revoked'
                                        ? 'text-xs font-medium text-red-700 dark:text-red-300'
                                        : 'text-xs font-medium text-emerald-800 dark:text-emerald-300'
                                    }
                                  >
                                    {decisionLabel(entry.decision)}
                                  </span>
                                  <span className="font-mono text-xs text-muted-foreground tabular-nums">
                                    v{entry.version} · {entry.policy_version}
                                  </span>
                                </div>
                                <span className="text-xs text-muted-foreground tabular-nums">
                                  {formatConsentTimestamp(entry.decided_at)}
                                </span>
                              </div>

                              {entry.reason && (
                                <p className="text-sm break-words text-muted-foreground">
                                  Alasan: {entry.reason}
                                </p>
                              )}

                              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
                                <span>{formatEventLabel(entry.event_name)}</span>
                                <div className="flex min-w-0 items-center gap-1.5">
                                  <span className="font-mono break-all">
                                    ID: {entry.correlation_id}
                                  </span>
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="icon"
                                    aria-label={`Salin ID permintaan ${entry.correlation_id}`}
                                    className="size-8 shrink-0"
                                    onClick={() => void handleCopy(entry.correlation_id)}
                                  >
                                    <Copy className="size-3.5" aria-hidden="true" />
                                  </Button>
                                </div>
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </>
        )}
      </main>

      <Dialog open={dialog !== null} onOpenChange={(open) => (!open ? closeDialog() : undefined)}>
        <DialogContent className="oxii-shell border border-border bg-card shadow-xl sm:max-w-lg">
          {dialog && dialogCopy && (
            <>
              <DialogHeader>
                <DialogTitle>
                  {dialog.mode === 'revoke'
                    ? `Cabut izin ${dialogCopy.label}?`
                    : `Pulihkan izin ${dialogCopy.label}?`}
                </DialogTitle>
                <DialogDescription>
                  {dialog.mode === 'revoke'
                    ? dialogCopy.consequence
                    : 'Mengaktifkan kembali tujuan pemrosesan opsional ini pada versi kebijakan saat ini.'}
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-4 py-2">
                <p className="text-xs text-muted-foreground">
                  Versi <span className="font-mono tabular-nums">v{dialog.item.version}</span> ·
                  Kebijakan <span className="font-mono">{dialog.item.policy_version}</span>
                </p>

                <div className="space-y-1.5">
                  <Label htmlFor="consent-reason">Alasan (opsional)</Label>
                  <Textarea
                    id="consent-reason"
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                    placeholder="Catatan singkat alasan perubahan izin"
                    maxLength={500}
                    rows={3}
                  />
                  <p className="text-xs text-muted-foreground">{reason.length}/500 karakter</p>
                </div>

                {formattedDialogError && (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 rounded-lg bg-red-50 px-3.5 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
                  >
                    <AlertTriangle
                      className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                      aria-hidden="true"
                    />
                    <div className="space-y-2">
                      <p className="font-medium">{formattedDialogError.title}</p>
                      <p>{formattedDialogError.message}</p>
                      {formattedDialogError.isConflict && (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          className="h-8 rounded-lg"
                          onClick={() => {
                            void refreshAll()
                            closeDialog()
                          }}
                        >
                          Muat ulang status terbaru
                        </Button>
                      )}
                    </div>
                  </div>
                )}
              </div>

              <DialogFooter className="gap-2 border-t border-border bg-muted">
                <Button
                  type="button"
                  variant="outline"
                  className="h-9 rounded-lg"
                  onClick={closeDialog}
                  disabled={isMutating}
                >
                  Batal
                </Button>
                <Button
                  type="button"
                  variant={dialog.mode === 'revoke' ? 'destructive' : 'default'}
                  className={
                    dialog.mode === 'revoke'
                      ? 'h-9 rounded-lg bg-red-700 text-white hover:bg-red-800 dark:bg-red-600 dark:hover:bg-red-700'
                      : 'h-9 rounded-lg'
                  }
                  onClick={() => void handleConfirm()}
                  disabled={isMutating}
                >
                  {isMutating && (
                    <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                  )}
                  {dialog.mode === 'revoke' ? 'Konfirmasi pencabutan' : 'Konfirmasi izin'}
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}
