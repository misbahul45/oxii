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
  kind: 'approve' | 'revision'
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
      expected_version: pending.version,
    })
    if (!approveParsed.success) {
      setFormError(approveParsed.error.issues[0]?.message ?? 'Persetujuan tidak valid.')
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
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Keputusan"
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
          const actionId = String((item as Record<string, unknown>).id ?? '')
          return (
            <Card key={actionId || JSON.stringify(item)}>
              <CardHeader>
                <CardTitle className="flex flex-wrap items-center gap-2">
                  Usulan {String(item.kind ?? 'tindakan')}
                  <Badge variant="secondary">{String(item.status ?? '')}</Badge>
                </CardTitle>
                <CardDescription>
                  v{String(item.version ?? '')} · dibuat{' '}
                  {formatDateTime(String(item.created_at ?? null))} · kebijakan v
                  {String(item.policy_version ?? '')}
                </CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                <dl className="grid gap-2 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="text-muted-foreground">Jumlah</dt>
                    <dd>{String(item.amount ?? '-')}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Alasan</dt>
                    <dd>{String(item.reason ?? '-')}</dd>
                  </div>
                  {item.status === 'revision' ? (
                    <div>
                      <dt className="text-muted-foreground">Alasan revisi</dt>
                      <dd>{String(item.revision_reason ?? '-')}</dd>
                    </div>
                  ) : null}
                </dl>
                {item.status === 'proposed' ? (
                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      onClick={() => {
                        setPending({
                          actionId,
                          version: Number(item.version ?? 1),
                          kind: 'approve',
                        })
                        setFormError(null)
                      }}
                    >
                      Setujui
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => {
                        setPending({
                          actionId,
                          version: Number(item.version ?? 1),
                          kind: 'revision',
                        })
                        setFormError(null)
                      }}
                    >
                      Minta revisi
                    </Button>
                  </div>
                ) : null}
              </CardContent>
            </Card>
          )
        })
      )}

      {pending ? (
        <Card>
          <CardHeader>
            <CardTitle>
              {pending.kind === 'approve' ? 'Konfirmasi persetujuan' : 'Minta revisi usulan'}
            </CardTitle>
            <CardDescription>
              {pending.kind === 'approve'
                ? 'Autentikasi ulang dengan kata sandi diperlukan sebelum keputusan dicatat.'
                : 'Usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi.'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={pending.kind === 'approve' ? handleApproveSubmit : handleRevisionSubmit}
              className="flex flex-col gap-3"
            >
              {formError ? (
                <Alert variant="destructive">
                  <AlertTitle>Keputusan gagal</AlertTitle>
                  <AlertDescription>{formError}</AlertDescription>
                </Alert>
              ) : null}
              {pending.kind === 'approve' ? (
                <div className="flex flex-col gap-1.5 sm:max-w-xs">
                  <Label htmlFor="decision-password">Kata sandi (autentikasi ulang)</Label>
                  <Input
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
                  <Label htmlFor="decision-revision-reason">Alasan revisi</Label>
                  <Textarea
                    id="decision-revision-reason"
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                    rows={3}
                    disabled={revisionMutation.isPending}
                  />
                </div>
              )}
              <div className="flex gap-2">
                <Button
                  type="submit"
                  variant={pending.kind === 'approve' ? 'default' : 'outline'}
                  disabled={
                    reauthMutation.isPending ||
                    approveMutation.isPending ||
                    revisionMutation.isPending
                  }
                >
                  {pending.kind === 'approve' ? 'Setujui usulan' : 'Kirim permintaan revisi'}
                </Button>
                <Button type="button" variant="ghost" onClick={closeDialog}>
                  Batal
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      ) : null}
    </main>
  )
}
