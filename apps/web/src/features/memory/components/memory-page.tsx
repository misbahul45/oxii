'use client'

import { Brain, Loader2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { EmptyState } from '@/components/shared/empty-state'
import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { formatDateTime, shortId } from '@/lib/format'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useConfirmPreference, useMemories, useRevokePreference } from '../hooks/use-memory'
import { memoryConfirmBodySchema, memoryRevokeBodySchema } from '../schemas/memory.schema'
import type { MemoryItem } from '../schemas/memory.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

function MemoryRow({
  item,
  workspaceSlug,
}: {
  item: MemoryItem
  workspaceSlug: string
}) {
  const revokeMutation = useRevokePreference()
  const [confirming, setConfirming] = useState(false)
  const [correction, setCorrection] = useState('')
  const [revokeError, setRevokeError] = useState<string | null>(null)

  function handleRevoke() {
    setRevokeError(null)
    const parsed = memoryRevokeBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      expected_version: item.version,
      correction,
    })
    if (!parsed.success) {
      setRevokeError(parsed.error.issues[0]?.message ?? 'Pencabutan tidak valid.')
      return
    }
    revokeMutation.mutate(
      { memoryId: item.id, body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => setConfirming(false),
        onError: (error) =>
          setRevokeError(errorMessage(error, 'Preferensi tidak dapat dicabut. Coba lagi.')),
      },
    )
  }

  return (
    <div className="flex flex-col gap-2 rounded-md border p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-medium">{item.preference}</span>
          <Badge variant="secondary">terkonfirmasi</Badge>
        </div>
        {confirming ? null : (
          <Button type="button" size="sm" variant="outline" onClick={() => setConfirming(true)}>
            Cabut
          </Button>
        )}
      </div>
      <span className="text-xs text-muted-foreground">
        Dikonfirmasi {formatDateTime(item.confirmed_at)} · versi sumber{' '}
        {shortId(item.version_id, 8)}… · digest {shortId(item.digest, 12)}…
      </span>
      {confirming ? (
        <div className="flex flex-col gap-2">
          {revokeError ? (
            <Alert variant="destructive">
              <AlertTitle>Pencabutan gagal</AlertTitle>
              <AlertDescription>{revokeError}</AlertDescription>
            </Alert>
          ) : null}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor={`memory-correction-${item.id}`}>Koreksi</Label>
            <Textarea
              id={`memory-correction-${item.id}`}
              value={correction}
              onChange={(event) => setCorrection(event.target.value)}
              rows={2}
              disabled={revokeMutation.isPending}
            />
          </div>
          <div className="flex gap-2">
            <Button
              type="button"
              size="sm"
              variant="destructive"
              disabled={revokeMutation.isPending}
              onClick={handleRevoke}
            >
              Ya, cabut
            </Button>
            <Button type="button" size="sm" variant="outline" onClick={() => setConfirming(false)}>
              Batal
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  )
}

export function MemoryPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const memoriesQuery = useMemories(workspaceSlug)
  const confirmMutation = useConfirmPreference()
  const [preference, setPreference] = useState('')
  const [versionId, setVersionId] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const items = memoriesQuery.data?.items ?? []

  function handleConfirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = memoryConfirmBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      preference,
      version_id: versionId.trim(),
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Preferensi tidak valid.')
      return
    }
    confirmMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => {
          setPreference('')
          setVersionId('')
        },
        onError: (error) =>
          setFormError(errorMessage(error, 'Preferensi tidak dapat dikonfirmasi. Coba lagi.')),
      },
    )
  }

  if (workspaceQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat ruang kerja…</p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceSlug) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Ruang kerja aktif tidak tersedia"
            description={errorMessage(
              workspaceQuery.error,
              'Pilih ruang kerja aktif terlebih dahulu sebelum membuka memori.',
            )}
            retryHref="/workspaces/switch"
            retryLabel="Ganti ruang kerja"
          />
        </div>
      </main>
    )
  }

  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Memori"
        description={`Preferensi terkonfirmasi untuk ruang kerja ${workspaceQuery.data?.name ?? workspaceSlug}. Memori yang dicabut tidak dipakai lagi dalam konteks baru.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Preferensi terkonfirmasi</CardTitle>
          <CardDescription>
            Hanya preferensi dengan bukti versi pengetahuan aktif yang ditampilkan.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {memoriesQuery.isLoading ? (
            <div className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Memuat memori…
            </div>
          ) : memoriesQuery.error ? (
            <ErrorState
              title="Memori tidak dapat dimuat"
              description={errorMessage(memoriesQuery.error, 'Coba muat ulang daftar memori.')}
              onRetry={() => memoriesQuery.refetch()}
            />
          ) : items.length === 0 ? (
            <EmptyState
              icon={Brain}
              title="Belum ada preferensi terkonfirmasi"
              description="Konfirmasi preferensi pertama dari versi pengetahuan aktif melalui formulir di bawah."
            />
          ) : (
            <div className="flex flex-col gap-2">
              {items.map((item) => (
                <MemoryRow key={item.id} item={item} workspaceSlug={workspaceSlug} />
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Konfirmasi preferensi baru</CardTitle>
          <CardDescription>
            Preferensi harus sama persis dengan isi versi pengetahuan aktif yang menjadi
            buktinya.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleConfirm} className="flex flex-col gap-3">
            {formError ? (
              <Alert variant="destructive">
                <AlertTitle>Konfirmasi gagal</AlertTitle>
                <AlertDescription>{formError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="memory-version-id">ID versi sumber</Label>
              <Input
                id="memory-version-id"
                value={versionId}
                onChange={(event) => setVersionId(event.target.value)}
                autoComplete="off"
                disabled={confirmMutation.isPending}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="memory-preference">Preferensi</Label>
              <Textarea
                id="memory-preference"
                value={preference}
                onChange={(event) => setPreference(event.target.value)}
                rows={3}
                disabled={confirmMutation.isPending}
              />
            </div>
            <div>
              <Button type="submit" disabled={confirmMutation.isPending}>
                {confirmMutation.isPending ? 'Mengonfirmasi…' : 'Konfirmasi preferensi'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </main>
  )
}
