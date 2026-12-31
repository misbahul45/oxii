'use client'

import { Brain, Loader2, Search } from 'lucide-react'
import Link from 'next/link'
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
import { formatDateTime } from '@/lib/format'

import { useKnowledgeDocuments, useKnowledgeSource } from '@/features/knowledge/hooks/use-knowledge'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useConfirmPreference, useMemories, useRevokePreference } from '../hooks/use-memory'
import { memoryConfirmBodySchema, memoryRevokeBodySchema } from '../schemas/memory.schema'
import type { MemoryItem } from '../schemas/memory.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

function MemoryRow({ item, workspaceSlug }: { item: MemoryItem; workspaceSlug: string }) {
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
        Dikonfirmasi {formatDateTime(item.confirmed_at)} · versi {item.version}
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

function MemoryWorkspace({ workspaceSlug }: { workspaceSlug: string }) {
  const memoriesQuery = useMemories(workspaceSlug)
  const confirmMutation = useConfirmPreference()
  const [searchInput, setSearchInput] = useState('')
  const [query, setQuery] = useState('')
  const [selectedVersionId, setSelectedVersionId] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const documentsQuery = useKnowledgeDocuments(workspaceSlug, { query, limit: 50, offset: 0 })
  const documents = documentsQuery.data?.items ?? []
  const selectedDocument = documents.find((item) => item.version_id === selectedVersionId) ?? null
  const sourceQuery = useKnowledgeSource(selectedDocument?.version_id ?? null, workspaceSlug)
  const source = sourceQuery.data
  const selectedSource =
    selectedDocument && source && source.version_id === selectedDocument.version_id ? source : null
  const preference = selectedSource && !selectedSource.archived_at ? selectedSource.content : ''
  const items = memoriesQuery.data?.items ?? []

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setQuery(searchInput.trim())
    setSelectedVersionId(null)
    setFormError(null)
  }

  function handleConfirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    if (!selectedDocument || !selectedSource || selectedSource.archived_at) {
      setFormError('Pilih sumber aktif yang masih tersedia sebelum mengonfirmasi preferensi.')
      return
    }
    const parsed = memoryConfirmBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      preference: selectedSource.content,
      version_id: selectedDocument.version_id,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Preferensi tidak valid.')
      return
    }
    confirmMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => {
          setSelectedVersionId(null)
          setFormError(null)
        },
        onError: (error) =>
          setFormError(errorMessage(error, 'Preferensi tidak dapat dikonfirmasi. Coba lagi.')),
      },
    )
  }

  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Standar Bisnis"
        description="Kelola aturan, kebijakan, dan prosedur yang digunakan OXII untuk membantu menjalankan bisnismu."
        actions={
          <>
            <Button asChild variant="outline">
              <Link href="/knowledge">Kelola revisi</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/copilot">Buka Copilot</Link>
            </Button>
          </>
        }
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
              description="Pilih sumber aktif lalu konfirmasi isi yang ditampilkan."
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
          <CardTitle>Cari sumber aktif</CardTitle>
          <CardDescription>
            Cari berdasarkan subjek atau isi versi yang sedang aktif.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSearch} className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex flex-1 flex-col gap-1.5">
              <Label htmlFor="memory-search">Cari standar</Label>
              <Input
                id="memory-search"
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="contoh: retur barang"
                autoComplete="off"
                disabled={confirmMutation.isPending}
              />
            </div>
            <Button type="submit" variant="secondary" disabled={confirmMutation.isPending}>
              <Search aria-hidden="true" />
              Cari
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Konfirmasi preferensi dari sumber aktif</CardTitle>
          <CardDescription>
            Subjek dan versi berasal dari dokumen aktif. Isi preferensi mengikuti sumber secara
            persis.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {formError ? (
            <Alert variant="destructive">
              <AlertTitle>Konfirmasi gagal</AlertTitle>
              <AlertDescription>{formError}</AlertDescription>
            </Alert>
          ) : null}

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="memory-source">Sumber aktif</Label>
            <select
              id="memory-source"
              className="h-8 w-full rounded-lg border border-input bg-background px-2.5 py-1 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50"
              value={selectedVersionId ?? ''}
              onChange={(event) => {
                setSelectedVersionId(event.target.value || null)
                setFormError(null)
              }}
              disabled={
                confirmMutation.isPending ||
                documentsQuery.isLoading ||
                Boolean(documentsQuery.error) ||
                documents.length === 0
              }
            >
              <option value="">Pilih subjek dan versi</option>
              {documents.map((item) => (
                <option key={item.version_id} value={item.version_id}>
                  {item.subject} · v{item.version}
                </option>
              ))}
            </select>
          </div>

          {documentsQuery.isLoading ? (
            <div role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Memuat sumber aktif…
            </div>
          ) : documentsQuery.error ? (
            <ErrorState
              title="Sumber aktif tidak dapat dimuat"
              description={errorMessage(documentsQuery.error, 'Coba muat ulang daftar sumber.')}
              onRetry={() => documentsQuery.refetch()}
              retryLabel="Coba lagi"
            />
          ) : documents.length === 0 ? (
            <EmptyState
              icon={Brain}
              title={query ? `Tidak ada sumber untuk "${query}"` : 'Belum ada sumber aktif'}
              description="Kelola revisi di Pengetahuan lalu kembali untuk mengonfirmasi standar."
            />
          ) : null}

          {selectedDocument ? (
            <div className="flex flex-col gap-3 rounded-md border p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{selectedDocument.subject}</span>
                <Badge variant="secondary">v{selectedDocument.version}</Badge>
              </div>
              {sourceQuery.isLoading ? (
                <div
                  role="status"
                  className="flex items-center gap-2 text-sm text-muted-foreground"
                >
                  <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  Memuat isi sumber…
                </div>
              ) : sourceQuery.error ? (
                <ErrorState
                  title="Isi sumber tidak dapat dimuat"
                  description={errorMessage(sourceQuery.error, 'Versi ini tidak lagi tersedia.')}
                  onRetry={() => sourceQuery.refetch()}
                  retryLabel="Coba lagi"
                />
              ) : selectedSource ? (
                <>
                  {selectedSource.archived_at ? (
                    <Alert variant="destructive">
                      <AlertTitle>Sumber tidak lagi aktif</AlertTitle>
                      <AlertDescription>
                        Pilih versi aktif lain atau kelola revisi sebelum mengonfirmasi.
                      </AlertDescription>
                    </Alert>
                  ) : null}
                  <section aria-label="Pratinjau isi" className="flex flex-col gap-2">
                    <span className="text-sm font-medium">Pratinjau isi</span>
                    <pre className="max-h-64 overflow-auto rounded-md bg-muted/40 p-3 text-sm leading-relaxed break-words whitespace-pre-wrap">
                      {selectedSource.content}
                    </pre>
                  </section>
                </>
              ) : null}
            </div>
          ) : null}

          <form onSubmit={handleConfirm} className="flex flex-col gap-3">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="memory-preference">Preferensi</Label>
              <Textarea
                id="memory-preference"
                value={preference}
                readOnly
                rows={5}
                placeholder="Pilih sumber aktif untuk melihat isi preferensi."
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

export function MemoryPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug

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

  return <MemoryWorkspace key={workspaceSlug} workspaceSlug={workspaceSlug} />
}
