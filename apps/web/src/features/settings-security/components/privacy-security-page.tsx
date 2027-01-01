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

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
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
import type { ConsentHistoryItem, ConsentItem } from '../schemas/settings-security.schema'
import { SettingsHeader } from './settings-header'

type PendingDialog = {
  item: ConsentItem
  mode: 'revoke' | 'grant'
}

const REQUEST_ID_FORMAT = /^[A-Za-z0-9_-]{8,128}$/

function formatTimestamp(value: string | null): string {
  if (!value) return 'Baseline active'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function decisionBadgeClass(decision: 'granted' | 'revoked'): string {
  if (decision === 'granted') {
    return 'border-emerald-700/30 bg-emerald-50 text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-300'
  }
  return 'border-red-700/30 bg-red-50 text-red-700 dark:border-red-500/40 dark:bg-red-950/60 dark:text-red-300'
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
        toast.success(`${dialog.item.label} revoked`)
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
        toast.success(`${dialog.item.label} granted`)
      }
      clearKey(signature)
      await refreshAll()
      setDialog(null)
      setReason('')
    } catch (error) {
      setDialogError(error instanceof Error ? error : new Error('Unable to save consent decision'))
    }
  }

  async function handleLookupSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = lookupInput.trim()
    setLookupError(null)
    if (!REQUEST_ID_FORMAT.test(trimmed)) {
      setLookupResult({ searched: false, found: false, record: null })
      setLookupError(
        'Enter a valid request ID (8 to 128 letters, numbers, dashes, or underscores).',
      )
      return
    }
    setLookupPending(true)
    try {
      const result = await lookupConsentRequest(trimmed)
      setLookupResult({ searched: true, found: result.found, record: result.record })
    } catch (error) {
      setLookupResult({ searched: false, found: false, record: null })
      setLookupError(error instanceof Error ? error.message : 'Unable to look up request ID.')
    } finally {
      setLookupPending(false)
    }
  }

  async function handleCopy(value: string) {
    try {
      await navigator.clipboard.writeText(value)
      toast.success('Copied request ID')
    } catch {
      toast.error('Clipboard access unavailable')
    }
  }

  function renderConsentRow(item: ConsentItem) {
    const isRevoked = item.decision === 'revoked'
    return (
      <div
        key={item.purpose}
        data-testid={`consent-row-${item.purpose}`}
        className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5 sm:flex-row sm:items-start sm:justify-between"
      >
        <div className="min-w-0 flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold text-foreground">{item.label}</h3>
            <Badge
              variant="outline"
              className={decisionBadgeClass(item.decision)}
              data-testid={`consent-status-${item.purpose}`}
            >
              {isRevoked ? 'Revoked' : 'Granted'}
            </Badge>
            <Badge
              variant="outline"
              className="font-mono text-xs text-muted-foreground"
              data-testid={`consent-version-${item.purpose}`}
            >
              v{item.version}
            </Badge>
            <Badge variant="outline" className="font-mono text-xs text-muted-foreground">
              Policy {item.policy_version}
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground">{item.description}</p>
          <p className="text-xs text-muted-foreground">
            {isRevoked
              ? `Withdrawn ${formatTimestamp(item.withdrawn_at)}`
              : `Last updated ${formatTimestamp(item.decided_at)}`}
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2 sm:justify-end">
          {item.purpose === 'optional_ai_processing' && (
            <Button asChild variant="outline" size="sm" className="h-9 rounded-xl px-3.5">
              <Link href="/settings/consent/revoke">AI flow</Link>
            </Button>
          )}
          {isRevoked ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 rounded-xl px-4"
              disabled={!canManage}
              onClick={() => openDialog(item, 'grant')}
            >
              Restore consent
            </Button>
          ) : (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 rounded-xl border-red-700/40 px-4 text-red-700 hover:bg-red-50 hover:text-red-800 dark:border-red-500/50 dark:text-red-300 dark:hover:bg-red-950/60"
              disabled={!canManage}
              onClick={() => openDialog(item, 'revoke')}
            >
              Revoke consent
            </Button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <SettingsHeader />

      <main className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6 lg:px-10">
        <div className="flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-1.5">
            <p className="text-xs font-semibold tracking-wider text-muted-foreground uppercase">
              Settings & Governance
            </p>
            <h1 className="font-heading text-3xl font-semibold tracking-tight text-foreground">
              Privacy & Consent Controls
            </h1>
            <p className="max-w-2xl text-sm text-muted-foreground">
              Review and revoke optional workspace processing consents with an append-only audit
              history and immediate enforcement checks.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 rounded-xl px-4"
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
              Refresh
            </Button>
            <Button asChild size="sm" className="h-9 rounded-xl px-4">
              <Link href="/settings/consent/revoke">
                <Sparkles aria-hidden="true" className="mr-2 size-4" />
                AI Consent Flow
              </Link>
            </Button>
          </div>
        </div>

        {overviewQuery.isLoading ? (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 py-16">
            <Loader2 className="size-6 animate-spin text-muted-foreground" aria-hidden="true" />
            <p className="text-sm text-muted-foreground">Loading consent controls...</p>
          </div>
        ) : overviewQuery.isError ? (
          <Alert className="border-red-700/40 bg-red-50 text-red-800 dark:border-red-500/50 dark:bg-red-950/50 dark:text-red-200">
            <ShieldAlert className="size-4 text-red-700 dark:text-red-300" aria-hidden="true" />
            <AlertTitle>Unable to load privacy controls</AlertTitle>
            <AlertDescription className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <span>
                {overviewQuery.error instanceof Error
                  ? overviewQuery.error.message
                  : 'Unexpected error while loading consent records.'}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-9 rounded-xl border-red-700/40 text-red-700 dark:border-red-400/50 dark:text-red-200"
                onClick={() => void refreshAll()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        ) : (
          <>
            {!canManage && (
              <Alert>
                <AlertTriangle className="size-4" aria-hidden="true" />
                <AlertTitle>Read-only access</AlertTitle>
                <AlertDescription>
                  Your workspace role is{' '}
                  <span className="font-semibold">{overview?.actor_role}</span>. Only an active
                  workspace owner or admin can revoke or restore consent.
                </AlertDescription>
              </Alert>
            )}

            <section
              aria-label="Consent summary"
              className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
            >
              <Card>
                <CardHeader className="pb-2">
                  <CardDescription>Granted</CardDescription>
                  <CardTitle className="font-heading text-3xl">{grantedCount}</CardTitle>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  Active optional purposes
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardDescription>Revoked</CardDescription>
                  <CardTitle className="font-heading text-3xl">{revokedCount}</CardTitle>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  Stopped purposes recorded in ledger
                </CardContent>
              </Card>

              <Card data-testid="ai-gate-kpi">
                <CardHeader className="pb-2">
                  <CardDescription>AI Processing Gate</CardDescription>
                  <CardTitle className="flex items-center gap-2 font-heading text-xl">
                    {aiGateQuery.data?.allowed === false ? (
                      <>
                        <ShieldAlert
                          aria-hidden="true"
                          className="size-5 text-red-700 dark:text-red-300"
                        />
                        <span className="text-red-700 dark:text-red-300">Blocked</span>
                      </>
                    ) : (
                      <>
                        <ShieldCheck
                          aria-hidden="true"
                          className="size-5 text-emerald-700 dark:text-emerald-300"
                        />
                        <span className="text-emerald-800 dark:text-emerald-300">Allowed</span>
                      </>
                    )}
                  </CardTitle>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  Live check for optional_ai_processing
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardDescription>Policy version</CardDescription>
                  <CardTitle className="font-mono text-2xl">{overview?.policy_version}</CardTitle>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  Append-only entries: {history.length}
                </CardContent>
              </Card>
            </section>

            <Tabs
              value={activeTab}
              onValueChange={(value) => setActiveTab(value as 'controls' | 'history')}
              className="space-y-4"
            >
              <TabsList className="grid w-full grid-cols-2 rounded-xl p-1 group-data-horizontal/tabs:h-auto sm:inline-flex sm:w-auto">
                <TabsTrigger
                  value="controls"
                  className="h-9 rounded-lg px-4 after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  Consent controls
                </TabsTrigger>
                <TabsTrigger
                  value="history"
                  className="h-9 rounded-lg px-4 after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  <History aria-hidden="true" className="mr-1.5 size-4" />
                  Audit history
                </TabsTrigger>
              </TabsList>

              <TabsContent value="controls" className="space-y-6">
                <section aria-labelledby="optional-processing-heading" className="space-y-3">
                  <div>
                    <h2
                      id="optional-processing-heading"
                      className="font-heading text-xl font-semibold text-foreground"
                    >
                      Optional processing
                    </h2>
                    <p className="text-sm text-muted-foreground">
                      Control non-essential analytics, telemetry, and marketing insights.
                    </p>
                  </div>
                  <div className="space-y-3">{processingItems.map(renderConsentRow)}</div>
                </section>

                <section aria-labelledby="optional-ai-heading" className="space-y-3">
                  <div>
                    <h2
                      id="optional-ai-heading"
                      className="font-heading text-xl font-semibold text-foreground"
                    >
                      Optional AI processing
                    </h2>
                    <p className="text-sm text-muted-foreground">
                      Revoking AI processing immediately blocks subsequent optional AI requests.
                    </p>
                  </div>
                  <div className="space-y-3">{aiItems.map(renderConsentRow)}</div>
                </section>
              </TabsContent>

              <TabsContent value="history" className="space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Look up request outcome</CardTitle>
                    <CardDescription>
                      If a network timeout occurred during revocation, verify the request ID before
                      retrying.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <form
                      onSubmit={(event) => void handleLookupSubmit(event)}
                      className="flex flex-col gap-3 sm:flex-row sm:items-end"
                    >
                      <div className="flex-1 space-y-1.5">
                        <Label htmlFor="lookup-request-id">Request ID</Label>
                        <Input
                          id="lookup-request-id"
                          value={lookupInput}
                          onChange={(event) => setLookupInput(event.target.value)}
                          placeholder="Enter correlation or request ID"
                          className="h-9 font-mono text-sm"
                        />
                      </div>
                      <Button
                        type="submit"
                        size="lg"
                        className="h-9 rounded-xl px-4"
                        disabled={lookupPending}
                      >
                        {lookupPending ? (
                          <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                        ) : (
                          <Search aria-hidden="true" className="mr-2 size-4" />
                        )}
                        Verify ID
                      </Button>
                    </form>

                    {lookupError && (
                      <Alert className="border-red-700/40 bg-red-50 text-red-800 dark:border-red-500/50 dark:bg-red-950/50 dark:text-red-200">
                        <AlertDescription>{lookupError}</AlertDescription>
                      </Alert>
                    )}

                    {lookupResult.searched && !lookupResult.found && (
                      <Alert>
                        <AlertDescription>
                          No consent decision was recorded for that request ID in this workspace.
                        </AlertDescription>
                      </Alert>
                    )}

                    {lookupResult.searched && lookupResult.record && (
                      <Alert className="border-emerald-700/30 bg-emerald-50 text-emerald-900 dark:border-emerald-500/40 dark:bg-emerald-950/50 dark:text-emerald-200">
                        <CheckCircle2 aria-hidden="true" className="size-4" />
                        <AlertTitle>Committed record found</AlertTitle>
                        <AlertDescription className="space-y-1 text-xs">
                          <p>
                            {lookupResult.record.purpose_label} set to{' '}
                            <span className="font-semibold">{lookupResult.record.decision}</span> (v
                            {lookupResult.record.version}, policy{' '}
                            {lookupResult.record.policy_version}).
                          </p>
                          <p className="font-mono break-all">
                            Event: {lookupResult.record.event_name} | Record:{' '}
                            {lookupResult.record.consent_id}
                          </p>
                        </AlertDescription>
                      </Alert>
                    )}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">Append-only decision ledger</CardTitle>
                    <CardDescription>
                      Every revocation and restoration records purpose, policy version, event, and
                      correlation ID.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    {history.length === 0 ? (
                      <div className="rounded-xl border border-dashed border-border px-6 py-10 text-center text-sm text-muted-foreground">
                        No consent changes have been recorded yet. Baseline optional processing
                        consents are active at version 1.
                      </div>
                    ) : (
                      <div className="space-y-3" data-testid="consent-history-list">
                        {history.map((entry) => (
                          <div
                            key={entry.consent_id}
                            data-testid="consent-history-entry"
                            data-correlation-id={entry.correlation_id}
                            className="flex flex-col gap-3 rounded-xl border border-border p-4"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="font-semibold text-foreground">
                                  {entry.purpose_label}
                                </span>
                                <Badge
                                  variant="outline"
                                  className={decisionBadgeClass(entry.decision)}
                                >
                                  {entry.decision === 'revoked' ? 'Revoked' : 'Granted'}
                                </Badge>
                                <Badge
                                  variant="outline"
                                  className="font-mono text-xs text-muted-foreground"
                                >
                                  v{entry.version}
                                </Badge>
                                <Badge
                                  variant="outline"
                                  className="font-mono text-xs text-muted-foreground"
                                >
                                  {entry.policy_version}
                                </Badge>
                              </div>
                              <span className="text-xs text-muted-foreground">
                                {formatTimestamp(entry.decided_at)}
                              </span>
                            </div>

                            {entry.reason && (
                              <p className="text-sm break-words text-muted-foreground">
                                Reason: {entry.reason}
                              </p>
                            )}

                            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-2.5 text-xs text-muted-foreground">
                              <span className="font-mono break-all">{entry.event_name}</span>
                              <div className="flex min-w-0 items-center gap-1.5">
                                <span className="font-mono break-all">
                                  ID: {entry.correlation_id}
                                </span>
                                <Button
                                  type="button"
                                  variant="ghost"
                                  size="icon"
                                  aria-label={`Copy request ID ${entry.correlation_id}`}
                                  className="size-7 shrink-0"
                                  onClick={() => void handleCopy(entry.correlation_id)}
                                >
                                  <Copy className="size-3.5" aria-hidden="true" />
                                </Button>
                              </div>
                            </div>
                          </div>
                        ))}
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
        <DialogContent className="sm:max-w-lg">
          {dialog && (
            <>
              <DialogHeader>
                <DialogTitle>
                  {dialog.mode === 'revoke'
                    ? `Revoke ${dialog.item.label}?`
                    : `Restore ${dialog.item.label}?`}
                </DialogTitle>
                <DialogDescription>
                  {dialog.mode === 'revoke'
                    ? dialog.item.consequence
                    : 'Re-enables this optional processing purpose under the current policy version.'}
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-4 py-2">
                <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  <Badge variant="outline" className="font-mono">
                    {dialog.item.purpose}
                  </Badge>
                  <Badge variant="outline" className="font-mono">
                    Current v{dialog.item.version}
                  </Badge>
                  <Badge variant="outline" className="font-mono">
                    Policy {dialog.item.policy_version}
                  </Badge>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="consent-reason">Reason (optional)</Label>
                  <Textarea
                    id="consent-reason"
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                    placeholder="Document why this consent is being updated"
                    maxLength={500}
                    rows={3}
                  />
                  <p className="text-xs text-muted-foreground">{reason.length}/500 characters</p>
                </div>

                {dialogError && (
                  <Alert className="border-red-700/40 bg-red-50 text-red-800 dark:border-red-500/50 dark:bg-red-950/50 dark:text-red-200">
                    <AlertTriangle
                      className="size-4 text-red-700 dark:text-red-300"
                      aria-hidden="true"
                    />
                    <AlertTitle>
                      {dialogError instanceof ConsentApiError ? dialogError.code : 'Action failed'}
                    </AlertTitle>
                    <AlertDescription className="space-y-2">
                      <p>{dialogError.message}</p>
                      {dialogError instanceof ConsentApiError && dialogError.status === 409 && (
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
                          Reload latest state
                        </Button>
                      )}
                    </AlertDescription>
                  </Alert>
                )}
              </div>

              <DialogFooter className="gap-2">
                <Button
                  type="button"
                  variant="outline"
                  className="h-9 rounded-xl"
                  onClick={closeDialog}
                  disabled={isMutating}
                >
                  Cancel
                </Button>
                <Button
                  type="button"
                  variant={dialog.mode === 'revoke' ? 'destructive' : 'default'}
                  className={
                    dialog.mode === 'revoke'
                      ? 'h-9 rounded-xl bg-red-700 text-white hover:bg-red-800 dark:bg-red-600 dark:hover:bg-red-700'
                      : 'h-9 rounded-xl'
                  }
                  onClick={() => void handleConfirm()}
                  disabled={isMutating}
                >
                  {isMutating && (
                    <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                  )}
                  {dialog.mode === 'revoke' ? 'Confirm revocation' : 'Confirm grant'}
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}
