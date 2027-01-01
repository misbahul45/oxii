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

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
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
import type { ConsentMutation } from '../schemas/settings-security.schema'
import { SettingsHeader } from './settings-header'

type AiPurpose = 'optional_ai_processing' | 'optional_ai_training'

function formatTimestamp(value: string | null): string {
  if (!value) return 'Not withdrawn'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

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
  const enforcement = enforcementQuery.data
  const canManage = overview?.can_manage_consent ?? false
  const isBusy = revokeAiMutation.isPending || grantMutation.isPending
  const isRevoked = enforcement?.decision === 'revoked' || currentItem?.decision === 'revoked'

  async function refreshState() {
    await Promise.all([overviewQuery.refetch(), enforcementQuery.refetch()])
  }

  async function handleRevoke() {
    if (!currentItem) return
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
      toast.success('Optional AI processing consent revoked')
    } catch (error) {
      setSubmitError(error instanceof Error ? error : new Error('Failed to revoke AI consent'))
    }
  }

  async function handleRestore() {
    if (!currentItem) return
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
      toast.success('Optional AI processing consent restored')
    } catch (error) {
      setSubmitError(error instanceof Error ? error : new Error('Failed to restore AI consent'))
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <SettingsHeader />

      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
        <div className="space-y-2 border-b border-border pb-6">
          <Link
            href="/settings/privacy"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-4" aria-hidden="true" />
            Back to Privacy & Consent Controls
          </Link>
          <h1 className="font-heading text-3xl font-semibold tracking-tight text-foreground">
            Revoke Optional AI Processing
          </h1>
          <p className="text-sm text-muted-foreground">
            Stop subsequent optional AI processing for this workspace and confirm the updated
            enforcement status immediately.
          </p>
        </div>

        {overviewQuery.isLoading || enforcementQuery.isLoading ? (
          <div className="flex flex-col items-center justify-center gap-3 py-16">
            <Loader2 className="size-6 animate-spin text-muted-foreground" aria-hidden="true" />
            <p className="text-sm text-muted-foreground">Checking AI consent status...</p>
          </div>
        ) : overviewQuery.isError || !currentItem ? (
          <Alert className="border-red-700/40 bg-red-50 text-red-800 dark:border-red-500/50 dark:bg-red-950/50 dark:text-red-200">
            <ShieldAlert className="size-4 text-red-700 dark:text-red-300" aria-hidden="true" />
            <AlertTitle>Unable to load AI consent state</AlertTitle>
            <AlertDescription>
              {overviewQuery.error instanceof Error
                ? overviewQuery.error.message
                : 'Consent state is currently unavailable.'}
            </AlertDescription>
          </Alert>
        ) : (
          <>
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="text-lg">Live enforcement status</CardTitle>
                  <Badge
                    variant="outline"
                    data-testid="ai-gate-badge"
                    className={
                      enforcement?.allowed === false
                        ? 'border-red-700/30 bg-red-50 text-red-700 dark:border-red-500/40 dark:bg-red-950/60 dark:text-red-300'
                        : 'border-emerald-700/30 bg-emerald-50 text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-300'
                    }
                  >
                    {enforcement?.allowed === false ? 'Blocked (Revoked)' : 'Allowed (Granted)'}
                  </Badge>
                </div>
                <CardDescription>
                  Read synchronously from PostgreSQL for tenant {overview?.tenant_id}.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="ai-purpose-select">AI processing purpose</Label>
                  <Select
                    value={selectedPurpose}
                    onValueChange={(value) => {
                      setSelectedPurpose(value as AiPurpose)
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
                    <SelectContent>
                      <SelectItem value="optional_ai_processing">Optional AI processing</SelectItem>
                      <SelectItem value="optional_ai_training">
                        Optional AI model improvement
                      </SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="grid grid-cols-1 gap-3 rounded-xl border border-border bg-muted/40 p-4 text-sm sm:grid-cols-3">
                  <div>
                    <p className="text-xs text-muted-foreground">Current decision</p>
                    <p className="font-semibold text-foreground capitalize">
                      {currentItem.decision}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Record version</p>
                    <p className="font-mono font-semibold text-foreground">
                      v{currentItem.version}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Policy version</p>
                    <p className="font-mono font-semibold text-foreground">
                      {currentItem.policy_version}
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-2.5 rounded-xl border border-border p-4 text-sm text-muted-foreground">
                  {enforcement?.allowed === false ? (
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
                    {enforcement?.allowed === false
                      ? `Optional processing is halted (withdrawn ${formatTimestamp(enforcement.withdrawn_at)}).`
                      : currentItem.consequence}
                  </p>
                </div>

                {!canManage && (
                  <Alert>
                    <AlertTriangle className="size-4" aria-hidden="true" />
                    <AlertTitle>Read-only access</AlertTitle>
                    <AlertDescription>
                      Your role ({overview?.actor_role}) cannot revoke optional AI processing
                      consent.
                    </AlertDescription>
                  </Alert>
                )}

                {!isRevoked && (
                  <div className="space-y-1.5">
                    <Label htmlFor="ai-revoke-reason">Reason (optional)</Label>
                    <Textarea
                      id="ai-revoke-reason"
                      value={reason}
                      onChange={(event) => setReason(event.target.value)}
                      placeholder="Optional note recorded in the consent ledger"
                      maxLength={500}
                      rows={3}
                    />
                    <p className="text-xs text-muted-foreground">{reason.length}/500 characters</p>
                  </div>
                )}

                {submitError && (
                  <Alert className="border-red-700/40 bg-red-50 text-red-800 dark:border-red-500/50 dark:bg-red-950/50 dark:text-red-200">
                    <AlertTriangle
                      aria-hidden="true"
                      className="size-4 text-red-700 dark:text-red-300"
                    />
                    <AlertTitle>
                      {submitError instanceof ConsentApiError ? submitError.code : 'Action failed'}
                    </AlertTitle>
                    <AlertDescription className="space-y-2">
                      <p>{submitError.message}</p>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="h-8 rounded-lg"
                        onClick={() => void refreshState()}
                      >
                        Reload state
                      </Button>
                    </AlertDescription>
                  </Alert>
                )}

                <div className="flex flex-wrap items-center justify-end gap-2.5 pt-2">
                  <Button asChild variant="outline" className="h-9 rounded-xl">
                    <Link href="/settings/privacy">Cancel</Link>
                  </Button>
                  {isRevoked ? (
                    <Button
                      type="button"
                      className="h-9 rounded-xl"
                      disabled={!canManage || isBusy}
                      onClick={() => void handleRestore()}
                    >
                      {isBusy && (
                        <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                      )}
                      Restore AI consent
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      className="h-9 rounded-xl bg-red-700 text-white hover:bg-red-800 dark:bg-red-600 dark:hover:bg-red-700"
                      disabled={!canManage || isBusy}
                      onClick={() => void handleRevoke()}
                    >
                      {isBusy && (
                        <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                      )}
                      Revoke AI consent
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>

            {receipt && (
              <Alert
                data-testid="ai-consent-receipt"
                className="border-emerald-700/30 bg-emerald-50 text-emerald-900 dark:border-emerald-500/40 dark:bg-emerald-950/50 dark:text-emerald-200"
              >
                <CheckCircle2 aria-hidden="true" className="size-4" />
                <AlertTitle>Decision committed and verified</AlertTitle>
                <AlertDescription className="space-y-1 text-xs">
                  <p>
                    Status: <span className="font-semibold">{receipt.decision}</span> | Version:{' '}
                    <span className="font-mono">v{receipt.version}</span> | Policy:{' '}
                    <span className="font-mono">{receipt.policy_version}</span>
                  </p>
                  <p className="font-mono break-all">Event: {receipt.event_name}</p>
                  <p
                    className="font-mono break-all"
                    data-testid="ai-receipt-correlation-id"
                    data-correlation-id={receipt.correlation_id}
                  >
                    Correlation ID: {receipt.correlation_id}
                  </p>
                  <p className="font-mono break-all">Consent ID: {receipt.consent_id}</p>
                </AlertDescription>
              </Alert>
            )}
          </>
        )}
      </main>
    </div>
  )
}
