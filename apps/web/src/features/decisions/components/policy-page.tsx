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
import { formatDateTime } from '@/lib/format'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import {
  useActivatePolicyRevision,
  usePolicies,
  useSetPolicyThreshold,
} from '../hooks/use-decisions'
import { policyActivateBodySchema, policySetBodySchema } from '../schemas/decisions.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function PolicyPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const policiesQuery = usePolicies(workspaceSlug)
  const setMutation = useSetPolicyThreshold()
  const activateMutation = useActivatePolicyRevision()
  const [threshold, setThreshold] = useState('')
  const [formError, setFormError] = useState<string | null>(null)

  const active = policiesQuery.data?.active ?? null
  const revisions = policiesQuery.data?.revisions ?? []

  function handleSetSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = policySetBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      threshold: Number(threshold),
      expected_version: active ? Number(active.version) : 0,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Kebijakan tidak valid.')
      return
    }
    setMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => setThreshold(''),
        onError: (error) =>
          setFormError(errorMessage(error, 'Batas persetujuan tidak dapat ditetapkan. Coba lagi.')),
      },
    )
  }

  function handleActivate(revisionId: string, version: number) {
    if (!workspaceSlug) return
    const parsed = policyActivateBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      expected_version: version,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Aktivasi tidak valid.')
      return
    }
    activateMutation.mutate(
      { policyId: revisionId, body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setFormError(errorMessage(error, 'Revisi kebijakan tidak dapat diaktifkan. Coba lagi.')),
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
    <main className="flex flex-1 flex-col gap-6 px-4 py-7 sm:px-8 lg:px-11 lg:py-10 [&_[data-slot=card]]:rounded-lg [&_[data-slot=card]]:border [&_[data-slot=card]]:shadow-none [&_[data-slot=card]]:ring-0">
      <PageHeader
        title="Kebijakan Otomasi"
        description={`Tetapkan batas persetujuan pengeluaran untuk bisnis ${workspaceQuery.data?.name ?? workspaceSlug}. Versi kebijakan baru berlaku untuk usulan berikutnya.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Batas persetujuan pengeluaran</CardTitle>
          <CardDescription>
            {active
              ? `Kebijakan aktif: v${active.version} dengan ambang ${active.threshold}.`
              : 'Belum ada kebijakan aktif. Tetapkan ambang pertama untuk bisnis ini.'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSetSubmit} className="flex flex-col gap-3">
            {formError ? (
              <Alert variant="destructive">
                <AlertTitle>Kebijakan gagal</AlertTitle>
                <AlertDescription>{formError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="flex flex-col gap-1.5 sm:max-w-xs">
              <Label htmlFor="policy-threshold">Ambang baru</Label>
              <Input
                id="policy-threshold"
                type="number"
                min={0}
                step={1}
                value={threshold}
                onChange={(event) => setThreshold(event.target.value)}
                disabled={setMutation.isPending}
              />
            </div>
            <div>
              <Button type="submit" disabled={setMutation.isPending}>
                {setMutation.isPending ? 'Menyimpan…' : 'Tetapkan batas baru'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Riwayat revisi kebijakan</CardTitle>
          <CardDescription>
            Evaluasi baru memakai revisi aktif; keputusan lama tetap dapat diaudit.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {policiesQuery.isLoading ? (
            <p className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" /> Memuat revisi…
            </p>
          ) : revisions.length === 0 ? (
            <p className="text-sm text-muted-foreground">Belum ada revisi kebijakan tercatat.</p>
          ) : (
            revisions.map((revision) => (
              <div
                key={revision.revision_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-md border p-3 text-sm"
              >
                <div className="flex flex-col gap-1">
                  <span className="flex items-center gap-2">
                    v{revision.version} · Rp{revision.threshold.toLocaleString('id-ID')}
                    <Badge variant={revision.status === 'active' ? 'default' : 'secondary'}>
                      {revision.status === 'active' ? 'Aktif' : 'Tidak aktif'}
                    </Badge>
                  </span>
                  <span className="text-muted-foreground">
                    {formatDateTime(revision.approved_at ?? null)}
                  </span>
                </div>
                {revision.status !== 'active' ? (
                  <Button
                    type="button"
                    variant="outline"
                    disabled={activateMutation.isPending}
                    onClick={() => handleActivate(revision.revision_id, revision.version)}
                  >
                    Aktifkan revisi
                  </Button>
                ) : null}
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </main>
  )
}
