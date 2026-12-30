'use client'

import { BookOpenText, FileText, Loader2, Search } from 'lucide-react'
import {
  useEffect,
  useRef,
  useState,
  type Dispatch,
  type FormEvent,
  type SetStateAction,
} from 'react'

import { EmptyState } from '@/components/shared/empty-state'
import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Textarea } from '@/components/ui/textarea'
import { formatDateTime, shortId } from '@/lib/format'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import {
  useArchiveKnowledgeVersion,
  useKnowledgeDocuments,
  useKnowledgeSource,
  useKnowledgeVersions,
  usePublishKnowledgeRevision,
} from '../hooks/use-knowledge'
import { knowledgePublishBodySchema, type KnowledgeDocumentItem } from '../schemas/knowledge.schema'
import { canAccessKnowledge } from '../access'
import { KnowledgeUpload } from './knowledge-upload'

const PAGE_SIZE = 20

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

function DocumentSourceDialog({
  versionId,
  workspaceSlug,
  onClose,
}: {
  versionId: string | null
  workspaceSlug: string | undefined
  onClose: () => void
}) {
  const sourceQuery = useKnowledgeSource(versionId, workspaceSlug)
  const source = sourceQuery.data

  return (
    <Dialog
      open={Boolean(versionId)}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex flex-wrap items-center gap-2">
            {source?.subject ?? 'Sumber dokumen'}
            {source ? <Badge variant="secondary">v{source.version}</Badge> : null}
          </DialogTitle>
          <DialogDescription>
            {source
              ? `Diterbitkan ${formatDateTime(source.published_at)} · digest ${shortId(source.digest, 12)}…`
              : 'Memuat konten versi terbit…'}
          </DialogDescription>
        </DialogHeader>
        {sourceQuery.isLoading ? (
          <div className="flex items-center gap-2 py-8 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            Memuat sumber…
          </div>
        ) : sourceQuery.error ? (
          <ErrorState
            title="Sumber tidak dapat dimuat"
            description={errorMessage(sourceQuery.error, 'Versi ini tidak lagi tersedia.')}
            onRetry={() => sourceQuery.refetch()}
          />
        ) : source ? (
          <ScrollArea className="max-h-[50vh] rounded-md border bg-muted/40 p-4">
            {source.source_name && (
              <p className="mb-3 text-sm break-all text-muted-foreground">
                {source.source_name} · {source.source_mime} · {source.chunk_count} segmen
              </p>
            )}
            <pre className="text-sm leading-relaxed break-words whitespace-pre-wrap">
              {source.content}
            </pre>
          </ScrollArea>
        ) : null}
      </DialogContent>
    </Dialog>
  )
}

function DocumentHistoryDialog({
  documentId,
  workspaceSlug,
  onClose,
}: {
  documentId: string | null
  workspaceSlug: string | undefined
  onClose: () => void
}) {
  const versionsQuery = useKnowledgeVersions(documentId, workspaceSlug)
  const archiveMutation = useArchiveKnowledgeVersion()
  const [pendingArchiveId, setPendingArchiveId] = useState<string | null>(null)
  const [archiveError, setArchiveError] = useState<string | null>(null)
  const items = versionsQuery.data?.items ?? []

  function confirmArchive(versionId: string) {
    if (!documentId || !workspaceSlug) return
    setArchiveError(null)
    archiveMutation.mutate(
      {
        body: { workspace_slug: workspaceSlug, document_id: documentId, version_id: versionId },
        idempotencyKey: crypto.randomUUID(),
      },
      {
        onSuccess: () => setPendingArchiveId(null),
        onError: (error) =>
          setArchiveError(errorMessage(error, 'Versi tidak dapat diarsipkan. Coba lagi.')),
      },
    )
  }

  return (
    <Dialog
      open={Boolean(documentId)}
      onOpenChange={(open) => {
        if (!open) {
          setPendingArchiveId(null)
          onClose()
        }
      }}
    >
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Riwayat versi</DialogTitle>
          <DialogDescription>
            Versi aktif dipakai untuk pencarian dan sitasi baru. Versi terarsip tetap dapat diaudit
            tetapi tidak dipakai lagi.
          </DialogDescription>
        </DialogHeader>
        {archiveError ? (
          <Alert variant="destructive">
            <AlertTitle>Gagal mengarsipkan</AlertTitle>
            <AlertDescription>{archiveError}</AlertDescription>
          </Alert>
        ) : null}
        {versionsQuery.isLoading ? (
          <div className="flex items-center gap-2 py-8 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            Memuat riwayat versi…
          </div>
        ) : versionsQuery.error ? (
          <ErrorState
            title="Riwayat tidak dapat dimuat"
            description={errorMessage(versionsQuery.error, 'Coba muat ulang riwayat versi.')}
            onRetry={() => versionsQuery.refetch()}
          />
        ) : items.length === 0 ? (
          <p className="py-6 text-sm text-muted-foreground">Belum ada versi untuk dokumen ini.</p>
        ) : (
          <div className="flex flex-col gap-2">
            {[...items]
              .sort((a, b) => b.version - a.version)
              .map((item) => (
                <div
                  key={item.version_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-md border p-3"
                >
                  <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">v{item.version}</span>
                      {item.archived_at ? (
                        <Badge variant="outline">Diarsipkan</Badge>
                      ) : item.active ? (
                        <Badge variant="secondary">Aktif</Badge>
                      ) : (
                        <Badge variant="outline">Terbit</Badge>
                      )}
                    </div>
                    <span className="text-xs text-muted-foreground">
                      {item.source_name ? `${item.source_name} · ` : ''}
                      {formatDateTime(item.published_at)} · digest {shortId(item.digest, 12)}…
                    </span>
                  </div>
                  {item.archived_at ? null : pendingArchiveId === item.version_id ? (
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="destructive"
                        disabled={archiveMutation.isPending}
                        onClick={() => confirmArchive(item.version_id)}
                      >
                        Ya, arsipkan
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setPendingArchiveId(null)}
                      >
                        Batal
                      </Button>
                    </div>
                  ) : (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => setPendingArchiveId(item.version_id)}
                    >
                      Arsipkan
                    </Button>
                  )}
                </div>
              ))}
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

type DraftState = {
  subject: string
  documentId: string
  version: string
  content: string
  prefillVersionId: string | null
}

const EMPTY_DRAFT: DraftState = {
  subject: '',
  documentId: '',
  version: '1',
  content: '',
  prefillVersionId: null,
}

function PublishRevisionCard({
  workspaceSlug,
  draft,
  setDraft,
  revisionRequest,
}: {
  workspaceSlug: string
  draft: DraftState
  setDraft: Dispatch<SetStateAction<DraftState>>
  revisionRequest: { item: KnowledgeDocumentItem; nonce: number } | null
}) {
  const publishMutation = usePublishKnowledgeRevision()
  const attempt = useRef<{ draft: DraftState; documentId: string; key: string } | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const prefillQuery = useKnowledgeSource(revisionRequest?.item.version_id ?? null, workspaceSlug)

  useEffect(() => {
    if (!revisionRequest) return
    setDraft({
      subject: revisionRequest.item.subject,
      documentId: revisionRequest.item.document_id,
      version: String(revisionRequest.item.version + 1),
      content: '',
      prefillVersionId: revisionRequest.item.version_id,
    })
  }, [revisionRequest, setDraft])

  useEffect(() => {
    const source = prefillQuery.data
    if (source && draft.prefillVersionId === source.version_id && !draft.content) {
      setDraft((current) => ({ ...current, content: source.content, prefillVersionId: null }))
    }
  }, [prefillQuery.data, draft.prefillVersionId, draft.content, setDraft])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    if (attempt.current?.draft !== draft) {
      attempt.current = {
        draft,
        documentId: draft.documentId.trim() || crypto.randomUUID(),
        key: crypto.randomUUID(),
      }
    }
    const parsed = knowledgePublishBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      document_id: attempt.current.documentId,
      subject: draft.subject,
      version: Number(draft.version),
      content: draft.content,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Isian revisi tidak valid.')
      return
    }
    publishMutation.mutate(
      { body: parsed.data, idempotencyKey: attempt.current.key },
      {
        onSuccess: (result) => {
          attempt.current = null
          setFormError(null)
          setDraft((current) => ({
            ...current,
            documentId: result.document_id,
            version: String(result.version + 1),
            content: '',
            prefillVersionId: null,
          }))
        },
        onError: (error) => {
          setFormError(errorMessage(error, 'Revisi tidak dapat diterbitkan. Coba lagi.'))
        },
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Terbitkan revisi teks</CardTitle>
        <CardDescription>
          Publikasikan versi baru sebuah dokumen. Kosongkan ID dokumen untuk membuat dokumen baru.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="flex flex-col gap-3">
          {formError ? (
            <Alert variant="destructive">
              <AlertTitle>Gagal menerbitkan</AlertTitle>
              <AlertDescription>{formError}</AlertDescription>
            </Alert>
          ) : null}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="knowledge-subject">Subjek</Label>
              <Input
                id="knowledge-subject"
                value={draft.subject}
                onChange={(event) =>
                  setDraft((current) => ({ ...current, subject: event.target.value }))
                }
                placeholder="contoh: Panduan Retur"
                autoComplete="off"
                disabled={publishMutation.isPending}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="knowledge-document-id">ID dokumen (opsional)</Label>
              <Input
                id="knowledge-document-id"
                value={draft.documentId}
                onChange={(event) =>
                  setDraft((current) => ({ ...current, documentId: event.target.value }))
                }
                placeholder="kosongkan untuk dokumen baru"
                autoComplete="off"
                disabled={publishMutation.isPending}
              />
            </div>
          </div>
          <div className="flex flex-col gap-1.5 sm:max-w-xs">
            <Label htmlFor="knowledge-version">Versi</Label>
            <Input
              id="knowledge-version"
              type="number"
              min={1}
              step={1}
              value={draft.version}
              onChange={(event) =>
                setDraft((current) => ({ ...current, version: event.target.value }))
              }
              disabled={publishMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="knowledge-content">Isi dokumen</Label>
            <Textarea
              id="knowledge-content"
              value={draft.content}
              onChange={(event) =>
                setDraft((current) => ({
                  ...current,
                  content: event.target.value,
                  prefillVersionId: null,
                }))
              }
              placeholder="Tulis isi revisi panduan di sini…"
              rows={8}
              disabled={publishMutation.isPending}
            />
          </div>
          <div>
            <Button type="submit" disabled={publishMutation.isPending}>
              {publishMutation.isPending ? 'Menerbitkan…' : 'Terbitkan revisi'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

export function KnowledgePage() {
  const workspaceQuery = useCurrentWorkspace()
  const allowed = !workspaceQuery.error && canAccessKnowledge(workspaceQuery.data)
  const slug = allowed ? workspaceQuery.data?.workspace_slug : undefined
  return <KnowledgeLibrary key={slug} workspaceQuery={workspaceQuery} readWorkspaceSlug={slug} />
}

function KnowledgeLibrary({
  workspaceQuery,
  readWorkspaceSlug,
}: {
  workspaceQuery: ReturnType<typeof useCurrentWorkspace>
  readWorkspaceSlug: string | undefined
}) {
  const activeWorkspaceSlug = workspaceQuery.data?.workspace_slug
  const membershipRole = workspaceQuery.data?.membership_role
  const [searchInput, setSearchInput] = useState('')
  const [query, setQuery] = useState('')
  const [offset, setOffset] = useState(0)
  const [selectedVersionId, setSourceSelection] = useState<string | null>(null)
  const [historyDocumentId, setHistorySelection] = useState<string | null>(null)
  const [draft, setDraft] = useState<DraftState>(EMPTY_DRAFT)
  const [revisionRequest, setRevisionRequest] = useState<{
    item: KnowledgeDocumentItem
    nonce: number
  } | null>(null)
  const revisionNonce = useRef(0)

  useEffect(() => {
    const timer = setTimeout(() => {
      setQuery(searchInput.trim())
      setOffset(0)
    }, 300)
    return () => clearTimeout(timer)
  }, [searchInput])

  const documentsQuery = useKnowledgeDocuments(readWorkspaceSlug, {
    query,
    limit: PAGE_SIZE,
    offset,
  })
  const documents = documentsQuery.data?.items ?? []

  function requestRevision(item: KnowledgeDocumentItem) {
    revisionNonce.current += 1
    setRevisionRequest({ item, nonce: revisionNonce.current })
  }

  if (workspaceQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat ruang kerja…</p>
      </main>
    )
  }

  if (workspaceQuery.error || !activeWorkspaceSlug) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Ruang kerja aktif tidak tersedia"
            description={errorMessage(
              workspaceQuery.error,
              'Pilih ruang kerja aktif terlebih dahulu sebelum membuka pengetahuan.',
            )}
            retryHref="/workspaces/switch"
            retryLabel="Ganti ruang kerja"
          />
        </div>
      </main>
    )
  }

  if (!readWorkspaceSlug) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Peran ruang kerja tidak diizinkan"
            description={
              membershipRole
                ? `Peran ${membershipRole} tidak dapat membaca atau menerbitkan dokumen pengetahuan. Hanya pemilik dan editor yang diizinkan.`
                : 'Peran ruang kerja tidak terbaca dari sesi aktif. Hanya pemilik dan editor yang diizinkan.'
            }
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
        title="Pengetahuan"
        description={`Dokumen terbit untuk ruang kerja ${workspaceQuery.data?.name ?? activeWorkspaceSlug}. Pencarian mengutip versi yang diterbitkan.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Cari dokumen</CardTitle>
          <CardDescription>
            Pencarian mencocokkan subjek dan isi versi yang sedang diterbitkan.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(event) => {
              event.preventDefault()
              setQuery(searchInput.trim())
              setOffset(0)
            }}
            className="flex flex-col gap-3 sm:flex-row sm:items-end"
          >
            <div className="flex flex-1 flex-col gap-1.5">
              <Label htmlFor="knowledge-search">Kata kunci</Label>
              <Input
                id="knowledge-search"
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="contoh: retur barang"
                autoComplete="off"
              />
            </div>
            <Button type="submit" variant="secondary">
              <Search aria-hidden="true" />
              Cari
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Dokumen terbit</CardTitle>
          <CardDescription>
            {documents.length} dokumen aktif pada halaman ini. Klik baris untuk melihat sumber
            versi.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {documentsQuery.isLoading ? (
            <div className="flex flex-col gap-2" aria-busy="true">
              {Array.from({ length: 3 }).map((_, index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          ) : documentsQuery.error ? (
            <ErrorState
              title="Dokumen tidak dapat dimuat"
              description={errorMessage(documentsQuery.error, 'Coba muat ulang daftar dokumen.')}
              onRetry={() => documentsQuery.refetch()}
            />
          ) : documents.length === 0 ? (
            <EmptyState
              icon={BookOpenText}
              title={query ? `Tidak ada dokumen untuk "${query}"` : 'Belum ada dokumen terbit'}
              description="Terbitkan revisi pertama melalui formulir di bawah untuk membuat dokumen baru."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Subjek</TableHead>
                    <TableHead>Versi</TableHead>
                    <TableHead>Diterbitkan</TableHead>
                    <TableHead>Digest</TableHead>
                    <TableHead className="text-right">Tindakan</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {documents.map((item) => (
                    <TableRow
                      key={item.version_id}
                      className="cursor-pointer"
                      onClick={() => setSourceSelection(item.version_id)}
                    >
                      <TableCell>
                        <div className="font-medium">{item.subject}</div>
                        <div className="text-xs text-muted-foreground">{item.excerpt}</div>
                      </TableCell>
                      <TableCell>
                        <Badge variant="secondary">v{item.version}</Badge>
                      </TableCell>
                      <TableCell>{formatDateTime(item.published_at)}</TableCell>
                      <TableCell className="font-mono text-xs">
                        {shortId(item.digest, 12)}…
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={(event) => {
                              event.stopPropagation()
                              setSourceSelection(item.version_id)
                            }}
                          >
                            <FileText aria-hidden="true" />
                            Sumber
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={(event) => {
                              event.stopPropagation()
                              setHistorySelection(item.document_id)
                            }}
                          >
                            Riwayat
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            size="sm"
                            onClick={(event) => {
                              event.stopPropagation()
                              requestRevision(item)
                            }}
                          >
                            Revisi
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <div className="mt-3 flex items-center justify-between">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={offset === 0 || documentsQuery.isFetching}
                  onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                >
                  Sebelumnya
                </Button>
                <span className="text-xs text-muted-foreground">Offset {offset}</span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={documents.length < PAGE_SIZE || documentsQuery.isFetching}
                  onClick={() => setOffset(offset + PAGE_SIZE)}
                >
                  Berikutnya
                </Button>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      <KnowledgeUpload workspaceSlug={activeWorkspaceSlug} />

      <PublishRevisionCard
        workspaceSlug={activeWorkspaceSlug}
        draft={draft}
        setDraft={setDraft}
        revisionRequest={revisionRequest}
      />

      <DocumentSourceDialog
        versionId={selectedVersionId}
        workspaceSlug={readWorkspaceSlug}
        onClose={() => setSourceSelection(null)}
      />

      <DocumentHistoryDialog
        documentId={historyDocumentId}
        workspaceSlug={readWorkspaceSlug}
        onClose={() => setHistorySelection(null)}
      />
    </main>
  )
}
