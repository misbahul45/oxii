'use client'

import { Loader2 } from 'lucide-react'
import Link from 'next/link'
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

import { useCancelAction, useProposePriceChange } from '../hooks/use-actions'
import { actionCancelBodySchema, actionProposeBodySchema } from '../schemas/actions.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function ActionCenter() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const proposeMutation = useProposePriceChange()
  const cancelMutation = useCancelAction()
  const [productId, setProductId] = useState('')
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('')
  const [expectedVersion, setExpectedVersion] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [confirmingCancel, setConfirmingCancel] = useState(false)
  const [cancelReason, setCancelReason] = useState('')
  const [cancelError, setCancelError] = useState<string | null>(null)
  const proposal = proposeMutation.data
  const cancelled = cancelMutation.data

  function handlePropose(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = actionProposeBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      product_id: productId.trim(),
      amount: Number(amount),
      reason,
      expected_version: Number(expectedVersion),
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Usulan tidak valid.')
      return
    }
    proposeMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setFormError(errorMessage(error, 'Usulan tidak dapat dibuat. Coba lagi.')),
      },
    )
  }

  function handleCancel() {
    if (!workspaceSlug || !proposal) return
    setCancelError(null)
    const parsed = actionCancelBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      expected_version: proposal.version,
      reason: cancelReason,
    })
    if (!parsed.success) {
      setCancelError(parsed.error.issues[0]?.message ?? 'Pembatalan tidak valid.')
      return
    }
    cancelMutation.mutate(
      { actionId: proposal.action_id, body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => setConfirmingCancel(false),
        onError: (error) =>
          setCancelError(errorMessage(error, 'Usulan tidak dapat dibatalkan. Coba lagi.')),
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
        title="Pusat Aksi"
        description={`Usulan perubahan harga untuk bisnis ${workspaceQuery.data?.name ?? workspaceSlug}. Usulan tidak mengubah harga produk sebelum disetujui dan dijalankan.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Usulan perubahan harga</CardTitle>
          <CardDescription>
            Manajer dapat mengusulkan harga baru berdasarkan versi harga saat ini. Harga produk
            tetap sama sampai eksekusi yang disetujui berjalan.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handlePropose} className="flex flex-col gap-3">
            {formError ? (
              <Alert variant="destructive">
                <AlertTitle>Usulan tidak valid</AlertTitle>
                <AlertDescription>{formError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="action-product-id">ID produk</Label>
                <Input
                  id="action-product-id"
                  value={productId}
                  onChange={(event) => setProductId(event.target.value)}
                  autoComplete="off"
                  disabled={proposeMutation.isPending}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="action-expected-version">Versi harga saat ini</Label>
                <Input
                  id="action-expected-version"
                  type="number"
                  min={1}
                  step={1}
                  value={expectedVersion}
                  onChange={(event) => setExpectedVersion(event.target.value)}
                  disabled={proposeMutation.isPending}
                />
              </div>
            </div>
            <div className="flex flex-col gap-1.5 sm:max-w-xs">
              <Label htmlFor="action-amount">Harga usulan</Label>
              <Input
                id="action-amount"
                type="number"
                min={0}
                step={1}
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
                disabled={proposeMutation.isPending}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="action-reason">Alasan</Label>
              <Textarea
                id="action-reason"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                rows={3}
                disabled={proposeMutation.isPending}
              />
            </div>
            <div>
              <Button type="submit" disabled={proposeMutation.isPending}>
                {proposeMutation.isPending ? 'Membuat usulan…' : 'Buat usulan'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {proposal ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-2">
              Usulan terbaru
              <Badge variant="secondary">{cancelled ? cancelled.status : proposal.status}</Badge>
            </CardTitle>
            <CardDescription>
              Usulan dibuat tanpa mengubah harga produk. Dibuat{' '}
              {formatDateTime(proposal.created_at)} dengan versi kebijakan {proposal.policy_version}
              .
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <dl className="grid gap-2 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-muted-foreground">ID aksi</dt>
                <dd className="font-mono text-xs">{proposal.action_id}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Harga usulan</dt>
                <dd>{proposal.amount}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Versi usulan</dt>
                <dd>v{proposal.version}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Alasan</dt>
                <dd>{proposal.reason}</dd>
              </div>
            </dl>
            {cancelled ? (
              <p className="text-sm text-muted-foreground">
                Usulan dibatalkan: {cancelled.reason ?? 'tanpa alasan tercatat'}.
              </p>
            ) : confirmingCancel ? (
              <div className="flex flex-col gap-3">
                {cancelError ? (
                  <Alert variant="destructive">
                    <AlertTitle>Pembatalan gagal</AlertTitle>
                    <AlertDescription>{cancelError}</AlertDescription>
                  </Alert>
                ) : null}
                <div className="flex flex-col gap-1.5">
                  <Label htmlFor="action-cancel-reason">Alasan pembatalan</Label>
                  <Textarea
                    id="action-cancel-reason"
                    value={cancelReason}
                    onChange={(event) => setCancelReason(event.target.value)}
                    rows={2}
                    disabled={cancelMutation.isPending}
                  />
                </div>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant="destructive"
                    disabled={cancelMutation.isPending}
                    onClick={handleCancel}
                  >
                    Ya, batalkan
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setConfirmingCancel(false)}
                  >
                    Kembali
                  </Button>
                </div>
              </div>
            ) : (
              <div className="flex flex-wrap gap-2">
                <Button type="button" variant="outline" onClick={() => setConfirmingCancel(true)}>
                  Batalkan usulan
                </Button>
                <Button type="button" variant="secondary" asChild>
                  <Link
                    href={`/decisions?action_id=${proposal.action_id}&version=${proposal.version}`}
                  >
                    Tinjau dan putuskan
                  </Link>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      ) : null}
    </main>
  )
}
