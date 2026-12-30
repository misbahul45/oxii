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
import { shortId } from '@/lib/format'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useLinkProduct, useResolveEntity } from '../hooks/use-knowledge-graph'
import {
  knowledgeGraphLinkBodySchema,
  knowledgeGraphResolveBodySchema,
  type KnowledgeGraphLinkResult,
} from '../schemas/knowledge-graph.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

function RelationshipCard({ result, title }: { result: KnowledgeGraphLinkResult; title: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          {title}
          <Badge variant="secondary">{result.status}</Badge>
        </CardTitle>
        <CardDescription>
          Relasi {shortId(result.id, 8)}… antara produk {shortId(result.product_id, 8)}… dan
          dokumen {shortId(result.document_id, 8)}… dengan digest {shortId(result.digest, 12)}…
        </CardDescription>
      </CardHeader>
    </Card>
  )
}

export function KnowledgeGraphPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const linkMutation = useLinkProduct()
  const resolveMutation = useResolveEntity()
  const [productId, setProductId] = useState('')
  const [linkVersionId, setLinkVersionId] = useState('')
  const [linkError, setLinkError] = useState<string | null>(null)
  const [resolveVersionId, setResolveVersionId] = useState('')
  const [candidateIds, setCandidateIds] = useState('')
  const [selectedId, setSelectedId] = useState('')
  const [resolveError, setResolveError] = useState<string | null>(null)

  function handleLink(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setLinkError(null)
    const parsed = knowledgeGraphLinkBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      product_id: productId.trim(),
      version_id: linkVersionId.trim(),
    })
    if (!parsed.success) {
      setLinkError(parsed.error.issues[0]?.message ?? 'Tautan tidak valid.')
      return
    }
    linkMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setLinkError(errorMessage(error, 'Produk tidak dapat ditautkan. Coba lagi.')),
      },
    )
  }

  function handleResolve(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setResolveError(null)
    const parsed = knowledgeGraphResolveBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      version_id: resolveVersionId.trim(),
      candidate_ids: candidateIds
        .split(/[\s,]+/)
        .map((value) => value.trim())
        .filter(Boolean),
      selected_id: selectedId.trim(),
    })
    if (!parsed.success) {
      setResolveError(parsed.error.issues[0]?.message ?? 'Penyelesaian tidak valid.')
      return
    }
    resolveMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setResolveError(errorMessage(error, 'Entitas tidak dapat diselesaikan. Coba lagi.')),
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
              'Pilih ruang kerja aktif terlebih dahulu sebelum membuka graf pengetahuan.',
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
        title="Graf Pengetahuan"
        description={`Relasi produk dan sumber pengetahuan aktif untuk ruang kerja ${workspaceQuery.data?.name ?? workspaceSlug}. Produk terarsip dan sumber tidak aktif ditolak.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Tautkan produk ke pengetahuan</CardTitle>
          <CardDescription>
            Editor menautkan produk katalog yang valid ke versi pengetahuan yang sedang aktif.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleLink} className="flex flex-col gap-3">
            {linkError ? (
              <Alert variant="destructive">
                <AlertTitle>Tautan gagal</AlertTitle>
                <AlertDescription>{linkError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="kg-product-id">ID produk</Label>
                <Input
                  id="kg-product-id"
                  value={productId}
                  onChange={(event) => setProductId(event.target.value)}
                  autoComplete="off"
                  disabled={linkMutation.isPending}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="kg-version-id">ID versi pengetahuan</Label>
                <Input
                  id="kg-version-id"
                  value={linkVersionId}
                  onChange={(event) => setLinkVersionId(event.target.value)}
                  autoComplete="off"
                  disabled={linkMutation.isPending}
                />
              </div>
            </div>
            <div>
              <Button type="submit" disabled={linkMutation.isPending}>
                {linkMutation.isPending ? 'Menautkan…' : 'Tautkan produk'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {linkMutation.data ? (
        <RelationshipCard result={linkMutation.data} title="Relasi terverifikasi" />
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Selesaikan entitas ambigu</CardTitle>
          <CardDescription>
            Cantumkan minimal dua kandidat produk, lalu pilih satu secara eksplisit. Sistem
            tidak memilih identitas yang tidak pasti secara diam-diam.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleResolve} className="flex flex-col gap-3">
            {resolveError ? (
              <Alert variant="destructive">
                <AlertTitle>Penyelesaian gagal</AlertTitle>
                <AlertDescription>{resolveError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="kg-resolve-version-id">ID versi sumber</Label>
              <Input
                id="kg-resolve-version-id"
                value={resolveVersionId}
                onChange={(event) => setResolveVersionId(event.target.value)}
                autoComplete="off"
                disabled={resolveMutation.isPending}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="kg-candidate-ids">ID kandidat produk</Label>
              <Textarea
                id="kg-candidate-ids"
                value={candidateIds}
                onChange={(event) => setCandidateIds(event.target.value)}
                rows={3}
                placeholder="Satu ID per baris"
                disabled={resolveMutation.isPending}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="kg-selected-id">ID produk terpilih</Label>
              <Input
                id="kg-selected-id"
                value={selectedId}
                onChange={(event) => setSelectedId(event.target.value)}
                autoComplete="off"
                disabled={resolveMutation.isPending}
              />
            </div>
            <div>
              <Button type="submit" disabled={resolveMutation.isPending}>
                {resolveMutation.isPending ? 'Menyelesaikan…' : 'Selesaikan entitas'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {resolveMutation.data ? (
        <RelationshipCard result={resolveMutation.data} title="Entitas terselesaikan" />
      ) : null}
    </main>
  )
}
