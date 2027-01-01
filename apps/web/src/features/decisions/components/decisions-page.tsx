'use client'

import { Loader2, ReceiptText } from 'lucide-react'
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
import { formatDateTime } from '@/lib/format'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import {
  useApproveDecision,
  useProposals,
  useReauthenticate,
  useRequestRevision,
} from '../hooks/use-decisions'
import {
  decisionApproveBodySchema,
  decisionReauthBodySchema,
  decisionRevisionBodySchema,
} from '../schemas/decisions.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

type PendingAction = {
  actionId: string
  version: number
  kind: 'approve' | 'revision' | 'reject'
  digest?: string
  highRisk?: boolean
}

export function DecisionsPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const proposalsQuery = useProposals(workspaceSlug)
  const reauthMutation = useReauthenticate()
  const approveMutation = useApproveDecision()
  const revisionMutation = useRequestRevision()
  const [pending, setPending] = useState<PendingAction | null>(null)
  const [password, setPassword] = useState('')
  const [reason, setReason] = useState('')
  const [formError, setFormError] = useState<string | null>(null)

  const saving = reauthMutation.isPending || approveMutation.isPending || revisionMutation.isPending

  function closeDialog() {
    setPending(null)
    setPassword('')
    setReason('')
    setFormError(null)
  }

  function handleApproveSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug || !pending) return
    setFormError(null)
    const approveParsed = decisionApproveBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      action_id: pending.actionId,
      decision: pending.kind === 'reject' ? 'rejected' : 'approved',
      ...(pending.kind === 'reject' ? { rejection_reason: reason } : {}),
      reviewed_sha256: pending.digest,
      expected_version: pending.version,
    })
    if (!approveParsed.success) {
      setFormError(approveParsed.error.issues[0]?.message ?? 'Persetujuan tidak valid.')
      return
    }
    if (pending.kind === 'reject' || !pending.highRisk) {
      approveMutation.mutate(
        { body: approveParsed.data, idempotencyKey: crypto.randomUUID() },
        {
          onSuccess: closeDialog,
          onError: (error) => setFormError(errorMessage(error, 'Keputusan belum tersimpan.')),
        },
      )
      return
    }
    const reauthParsed = decisionReauthBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      password,
    })
    if (!reauthParsed.success) {
      setFormError(reauthParsed.error.issues[0]?.message ?? 'Autentikasi ulang tidak valid.')
      return
    }
    reauthMutation.mutate(
      { body: reauthParsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: (grant) => {
          approveMutation.mutate(
            {
              body: { ...approveParsed.data, reauth_token: grant.reauth_token },
              idempotencyKey: crypto.randomUUID(),
            },
            {
              onSuccess: () => closeDialog(),
              onError: (error) =>
                setFormError(errorMessage(error, 'Persetujuan tidak dapat diproses. Coba lagi.')),
            },
          )
        },
        onError: (error) =>
          setFormError(errorMessage(error, 'Autentikasi ulang gagal. Periksa kata sandi Anda.')),
      },
    )
  }

  function handleRevisionSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug || !pending) return
    setFormError(null)
    const parsed = decisionRevisionBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      expected_version: pending.version,
      reason,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Permintaan revisi tidak valid.')
      return
    }
    revisionMutation.mutate(
      { actionId: pending.actionId, body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => closeDialog(),
        onError: (error) =>
          setFormError(errorMessage(error, 'Revisi tidak dapat diminta. Coba lagi.')),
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

  const items = proposalsQuery.data?.items ?? []

  return (
    <main className="flex flex-1 flex-col gap-6 px-4 py-7 sm:px-8 lg:px-11 lg:py-10">
      <PageHeader
        title="Tinjau usulan"
        description={`Tinjau dan putuskan usulan pada bisnis ${workspaceQuery.data?.name ?? workspaceSlug}. Keputusan terikat pada versi usulan dan identitas Anda.`}
      />

      {proposalsQuery.isLoading ? (
        <Card>
          <CardContent className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" aria-hidden="true" /> Memuat usulan…
          </CardContent>
        </Card>
      ) : proposalsQuery.error ? (
        <ErrorState
          title="Usulan tidak dapat dimuat"
          description={errorMessage(proposalsQuery.error, 'Muat ulang daftar usulan.')}
          onRetry={() => proposalsQuery.refetch()}
          retryLabel="Coba lagi"
        />
      ) : items.length === 0 ? (
        <Card>
          <CardContent className="py-6 text-sm text-muted-foreground">
            Belum ada usulan pada bisnis ini.
          </CardContent>
        </Card>
      ) : (
        items.map((item) => {
          const actionId = item.id
          return (
            <Card key={actionId} className="rounded-lg border shadow-none ring-0">
              <CardHeader>
                <CardTitle className="flex flex-wrap items-center gap-2">
                  <ReceiptText size={20} />
                  {item.kind === 'price_change' ? 'Perubahan harga' : 'Usulan tindakan'}
                  <Badge variant="secondary">
                    {{
                      proposed: 'Menunggu keputusan',
                      revision: 'Perlu revisi',
                      rejected: 'Ditolak',
                      approved: 'Disetujui',
                      cancelled: 'Dibatalkan',
                      executed: 'Dieksekusi',
                    }[item.status] ?? item.status}
                  </Badge>
                </CardTitle>
                <CardDescription>
                  v{String(item.version ?? '')} · dibuat{' '}
                  {formatDateTime(String(item.created_at ?? null))} · kebijakan v
                  {String(item.policy_version ?? '')}
                </CardDescription>
              </CardHeader>
              <CardContent className="grid gap-6 lg:grid-cols-[minmax(0,1.6fr)_minmax(240px,1fr)]">
                <dl className="grid gap-4 text-sm [&_dd]:text-right [&_dd]:wrap-anywhere [&>div]:flex [&>div]:justify-between [&>div]:gap-4">
                  <div>
                    <dt className="text-muted-foreground">Risiko</dt>
                    <dd>{item.high_risk ? 'Tinggi' : 'Standar'}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Integritas SHA-256</dt>
                    <dd className="max-w-48 font-mono text-xs break-all">
                      {item.payload_sha256 ?? 'Perlu ditinjau ulang'}
                    </dd>
                  </div>
                  {item.original_amount !== undefined && (
                    <div>
                      <dt className="text-muted-foreground">Harga saat ini</dt>
                      <dd>Rp{item.original_amount.toLocaleString('id-ID')}</dd>
                    </div>
                  )}
                  <div>
                    <dt className="text-muted-foreground">Harga usulan</dt>
                    <dd>
                      {item.amount === undefined ? '–' : 'Rp' + item.amount.toLocaleString('id-ID')}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Alasan</dt>
                    <dd>{String(item.reason ?? '-')}</dd>
                  </div>
                  {item.status === 'rejected' && item.rejection_reason ? (
                    <div>
                      <dt className="text-muted-foreground">Alasan penolakan</dt>
                      <dd className="break-words">{item.rejection_reason}</dd>
                    </div>
                  ) : null}
                  {item.status === 'revision' ? (
                    <div>
                      <dt className="text-muted-foreground">Alasan revisi</dt>
                      <dd>{String(item.revision_reason ?? '-')}</dd>
                    </div>
                  ) : null}
                </dl>
                {item.status === 'proposed' && item.is_proposer ? (
                  <p className="rounded-md bg-muted p-4 text-sm">
                    Anda membuat usulan ini. Keputusan harus diberikan secara independen.
                  </p>
                ) : item.status === 'proposed' && item.payload_sha256 ? (
                  <div className="flex flex-col gap-3 rounded-lg border p-5">
                    <h2 className="text-lg font-semibold">Keputusan Anda</h2>
                    <Button
                      type="button"
                      disabled={saving}
                      onClick={() => {
                        closeDialog()
                        setPending({
                          actionId,
                          version: Number(item.version ?? 1),
                          kind: 'approve',
                          digest: item.payload_sha256,
                          highRisk: item.high_risk,
                        })
                      }}
                    >
                      Setujui
                    </Button>
                    <Button
                      type="button"
                      disabled={saving}
                      variant="outline"
                      onClick={() => {
                        closeDialog()
                        setPending({
                          actionId,
                          version: Number(item.version ?? 1),
                          kind: 'revision',
                        })
                      }}
                    >
                      Minta revisi
                    </Button>
                    <Button
                      type="button"
                      disabled={saving}
                      variant="ghost"
                      onClick={() => {
                        closeDialog()
                        setPending({
                          actionId,
                          version: item.version,
                          digest: item.payload_sha256,
                          kind: 'reject',
                        })
                      }}
                    >
                      Tolak usulan
                    </Button>
                  </div>
                ) : null}
                {pending?.actionId === actionId && item.status === 'proposed' ? (
                  <Card className="mx-auto w-full max-w-2xl rounded-lg border shadow-none ring-0">
                    <CardHeader>
                      <CardTitle>
                        {pending.kind === 'reject'
                          ? 'Tolak usulan ini?'
                          : pending.kind === 'approve'
                            ? 'Konfirmasi persetujuan'
                            : 'Minta revisi usulan'}
                      </CardTitle>
                      <CardDescription>
                        {pending.kind === 'reject'
                          ? 'Usulan yang ditolak tidak dapat dieksekusi.'
                          : pending.kind === 'approve' && !pending.highRisk
                            ? 'Konfirmasi keputusan atas versi yang ditinjau.'
                            : pending.kind === 'approve'
                              ? 'Autentikasi ulang dengan kata sandi diperlukan sebelum keputusan dicatat.'
                              : 'Usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi.'}
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <form
                        onSubmit={
                          pending.kind !== 'revision' ? handleApproveSubmit : handleRevisionSubmit
                        }
                        className="flex flex-col gap-3"
                      >
                        {formError ? (
                          <Alert variant="destructive">
                            <AlertTitle>Keputusan gagal</AlertTitle>
                            <AlertDescription>{formError}</AlertDescription>
                          </Alert>
                        ) : null}
                        {pending.kind === 'approve' && !pending.highRisk ? null : pending.kind ===
                          'approve' ? (
                          <div className="flex flex-col gap-1.5 sm:max-w-xs">
                            <Label htmlFor="decision-password">
                              Kata sandi (autentikasi ulang)
                            </Label>
                            <Input
                              autoFocus
                              id="decision-password"
                              type="password"
                              value={password}
                              onChange={(event) => setPassword(event.target.value)}
                              autoComplete="current-password"
                              disabled={reauthMutation.isPending || approveMutation.isPending}
                            />
                          </div>
                        ) : (
                          <div className="flex flex-col gap-1.5">
                            <Label htmlFor="decision-revision-reason">
                              {pending.kind === 'reject' ? 'Alasan penolakan' : 'Alasan revisi'}
                            </Label>
                            <Textarea
                              autoFocus
                              id="decision-revision-reason"
                              value={reason}
                              onChange={(event) => setReason(event.target.value)}
                              rows={3}
                              disabled={revisionMutation.isPending || approveMutation.isPending}
                            />
                          </div>
                        )}
                        <div className="flex gap-2">
                          <Button
                            type="submit"
                            variant={pending.kind === 'approve' ? 'default' : 'outline'}
                            disabled={saving}
                          >
                            {pending.kind === 'reject'
                              ? 'Konfirmasi penolakan'
                              : pending.kind === 'approve'
                                ? 'Setujui usulan'
                                : 'Kirim permintaan revisi'}
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            disabled={saving}
                            onClick={closeDialog}
                          >
                            Batal
                          </Button>
                        </div>
                      </form>
                    </CardContent>
                  </Card>
                ) : null}
              </CardContent>
            </Card>
          )
        })
      )}
    </main>
  )
}
