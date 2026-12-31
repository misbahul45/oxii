'use client'

import { useQueryClient } from '@tanstack/react-query'
import { FileText, Loader2, Upload } from 'lucide-react'
import { useEffect, useId, useRef, useState, type ChangeEvent, type FormEvent } from 'react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Progress } from '@/components/ui/progress'
import { formatFileSize } from '@/features/uploads/components/upload-policy'
import { shortId } from '@/lib/format'

import {
  KNOWLEDGE_UPLOAD_ACCEPT,
  KNOWLEDGE_UPLOAD_ACCEPTED_LABEL,
  MAX_KNOWLEDGE_UPLOAD_LABEL,
  UploadRejected,
  publishKnowledgeUpload,
  reviewKnowledgeFile,
  type KnowledgeUploadResult,
} from '../api/upload.api'
import { KNOWLEDGE_DOCUMENTS_QUERY_KEY } from '../hooks/use-knowledge'

const NEW_DOCUMENT_VERSION = 1

type Publication = {
  file: File
  documentId: string
  subject: string
  idempotencyKey: string
}

type UploadState =
  | { status: 'empty' }
  | { status: 'invalid'; message: string }
  | { status: 'review'; publication: Publication }
  | { status: 'publishing'; publication: Publication; percent: number }
  | { status: 'error'; publication: Publication; message: string; retryable: boolean }
  | { status: 'published'; result: KnowledgeUploadResult }

function publicationOf(state: UploadState): Publication | null {
  if (state.status === 'review' || state.status === 'publishing') return state.publication
  if (state.status === 'error') return state.publication
  return null
}

function carriedSubject(state: UploadState): string {
  const publication = publicationOf(state)
  if (publication) return publication.subject
  if (state.status === 'published') return state.result.subject
  return ''
}

function reviewPublication(file: File, subject: string): Publication {
  return {
    file,
    documentId: crypto.randomUUID(),
    subject,
    idempotencyKey: crypto.randomUUID(),
  }
}

function failureMessage(error: unknown): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message.trim()
  return 'Berkas gagal diterbitkan. Coba lagi.'
}

function FilePreview({ file }: { file: File }) {
  const [preview, setPreview] = useState<string>()
  useEffect(() => {
    const reader = new FileReader()
    reader.onload = () => setPreview(String(reader.result))
    reader.onerror = () => setPreview('Pratinjau tidak dapat dimuat.')
    reader.readAsText(file.slice(0, 4096))
    return () => reader.abort()
  }, [file])
  return (
    <pre className="max-h-44 overflow-auto rounded-md bg-muted p-3 text-sm break-words whitespace-pre-wrap">
      {preview ?? 'Memuat pratinjau…'}
    </pre>
  )
}

export function KnowledgeUpload({
  workspaceSlug,
  onPublished,
}: {
  workspaceSlug: string
  onPublished?: (subject: string) => void
}) {
  const [state, setState] = useState<UploadState>({ status: 'empty' })
  const queryClient = useQueryClient()
  const fileFieldId = useId()
  const subjectFieldId = useId()
  const hintId = useId()
  const fileInput = useRef<HTMLInputElement>(null)
  const inFlight = useRef(false)

  const publication = publicationOf(state)
  const publishing = state.status === 'publishing'

  function handleChoose(event: ChangeEvent<HTMLInputElement>) {
    const candidate = event.target.files?.[0]
    if (!candidate) {
      setState({ status: 'empty' })
      return
    }
    const review = reviewKnowledgeFile(candidate)
    if (!review.ok) {
      setState({ status: 'invalid', message: review.message })
      return
    }
    setState({ status: 'review', publication: reviewPublication(candidate, carriedSubject(state)) })
  }

  function handleSubject(value: string) {
    setState((current) => {
      if (current.status === 'review') {
        return { status: 'review', publication: { ...current.publication, subject: value } }
      }
      if (current.status === 'error') {
        return {
          status: 'review',
          publication: {
            ...current.publication,
            subject: value,
            idempotencyKey: crypto.randomUUID(),
          },
        }
      }
      return current
    })
  }

  async function publish(candidate: Publication) {
    if (inFlight.current) return
    const subject = candidate.subject.trim()
    if (!subject) {
      setState({
        status: 'error',
        publication: candidate,
        message: 'Subjek wajib diisi.',
        retryable: false,
      })
      return
    }

    const attempted = { ...candidate, subject }
    inFlight.current = true
    setState({ status: 'publishing', publication: attempted, percent: 0 })
    try {
      const result = await publishKnowledgeUpload({
        workspaceSlug,
        documentId: attempted.documentId,
        subject: attempted.subject,
        version: NEW_DOCUMENT_VERSION,
        file: attempted.file,
        idempotencyKey: attempted.idempotencyKey,
        onProgress: (percent) =>
          setState((current) =>
            current.status === 'publishing' ? { ...current, percent } : current,
          ),
      })
      await queryClient.invalidateQueries({ queryKey: KNOWLEDGE_DOCUMENTS_QUERY_KEY })
      setState({ status: 'published', result })
      onPublished?.(result.subject)
      if (fileInput.current) fileInput.current.value = ''
    } catch (error) {
      setState({
        status: 'error',
        publication: attempted,
        message: failureMessage(error),
        retryable: !(error instanceof UploadRejected),
      })
    } finally {
      inFlight.current = false
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (state.status !== 'review') return
    void publish(state.publication)
  }

  function reset() {
    setState({ status: 'empty' })
    if (fileInput.current) fileInput.current.value = ''
  }

  return (
    <Card>
      <CardHeader>
        <h2 className="text-lg font-semibold">Unggah berkas pengetahuan</h2>
        <p className="text-sm text-muted-foreground">
          Pilih berkas sumber, tinjau isinya, lalu terbitkan sebagai versi {NEW_DOCUMENT_VERSION}{' '}
          dokumen baru. Format yang diterima: {KNOWLEDGE_UPLOAD_ACCEPTED_LABEL}. Maksimal{' '}
          {MAX_KNOWLEDGE_UPLOAD_LABEL}.
        </p>
      </CardHeader>
      <CardContent>
        <form className="flex flex-col gap-3" onSubmit={handleSubmit} noValidate>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor={fileFieldId}>Berkas sumber</Label>
            <Input
              id={fileFieldId}
              name="file"
              type="file"
              accept={KNOWLEDGE_UPLOAD_ACCEPT}
              ref={fileInput}
              onChange={handleChoose}
              disabled={publishing}
              aria-describedby={hintId}
            />
            <p id={hintId} className="text-xs text-muted-foreground">
              PDF, dokumen Office, dan gambar ditolak. Isi berkas diperiksa sebelum terbit.
            </p>
          </div>

          {publication ? (
            <div className="flex flex-col gap-3 rounded-lg border p-3">
              <p className="flex items-center gap-2 font-medium">
                <FileText className="size-4" aria-hidden="true" />
                Tinjau berkas
              </p>
              <dl className="grid gap-2 text-sm sm:grid-cols-2">
                <div className="flex flex-col gap-0.5">
                  <dt className="text-xs text-muted-foreground">Nama berkas</dt>
                  <dd className="font-medium break-all">{publication.file.name}</dd>
                </div>
                <div className="flex flex-col gap-0.5">
                  <dt className="text-xs text-muted-foreground">Ukuran</dt>
                  <dd>{formatFileSize(publication.file.size)}</dd>
                </div>
                <div className="flex flex-col gap-0.5">
                  <dt className="text-xs text-muted-foreground">Versi</dt>
                  <dd>
                    <Badge variant="secondary">v{NEW_DOCUMENT_VERSION}</Badge>
                  </dd>
                </div>
                <div className="flex flex-col gap-0.5">
                  <dt className="text-xs text-muted-foreground">ID dokumen baru</dt>
                  <dd className="font-mono text-xs" title={publication.documentId}>
                    {shortId(publication.documentId, 8)}…
                  </dd>
                </div>
              </dl>
              <FilePreview key={publication.documentId} file={publication.file} />
              <div className="flex flex-col gap-1.5">
                <Label htmlFor={subjectFieldId}>Subjek</Label>
                <Input
                  id={subjectFieldId}
                  maxLength={150}
                  value={publication.subject}
                  onChange={(event) => handleSubject(event.target.value)}
                  placeholder="contoh: panduan retur"
                  autoComplete="off"
                  disabled={publishing}
                />
              </div>
              <p className="text-xs text-muted-foreground">
                Berkas diperiksa di server sebelum diterbitkan. Tinjau subjek dan berkas di atas,
                lalu terbitkan secara eksplisit.
              </p>
            </div>
          ) : null}

          {state.status === 'publishing' ? (
            <div role="status" className="flex flex-col gap-1.5">
              <span className="text-sm text-muted-foreground">
                Mengunggah berkas… {state.percent}%
              </span>
              <Progress value={state.percent} aria-label="Kemajuan unggahan berkas" />
            </div>
          ) : null}

          {state.status === 'invalid' ? (
            <Alert variant="destructive">
              <AlertTitle>Berkas tidak dapat dipakai</AlertTitle>
              <AlertDescription>{state.message}</AlertDescription>
            </Alert>
          ) : null}

          {state.status === 'error' ? (
            <Alert variant="destructive">
              <AlertTitle>Berkas gagal diterbitkan</AlertTitle>
              <AlertDescription>{state.message}</AlertDescription>
            </Alert>
          ) : null}

          {state.status === 'published' ? (
            <div role="status" className="flex flex-col gap-1 rounded-lg bg-muted/50 p-3">
              <p className="font-medium">Berkas diterbitkan</p>
              <p className="text-sm text-muted-foreground">
                {state.result.subject} · v{state.result.version}
                {state.result.chunk_count ? ` · ${state.result.chunk_count} segmen` : ''}
              </p>
              {state.result.source_digest ? (
                <p className="text-xs text-muted-foreground">
                  Digest sumber {shortId(state.result.source_digest, 12)}…
                </p>
              ) : null}
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="mt-1 w-fit"
                onClick={reset}
              >
                Unggah berkas lain
              </Button>
            </div>
          ) : null}

          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit" disabled={state.status !== 'review'}>
              {publishing ? (
                <Loader2 className="animate-spin" aria-hidden="true" />
              ) : (
                <Upload aria-hidden="true" />
              )}
              {publishing ? 'Menerbitkan…' : 'Terbitkan berkas'}
            </Button>
            {state.status === 'error' && state.retryable ? (
              <Button
                type="button"
                variant="outline"
                onClick={() => void publish(state.publication)}
              >
                Coba lagi
              </Button>
            ) : null}
            {publication && !publishing ? (
              <Button type="button" variant="ghost" onClick={reset}>
                Batalkan
              </Button>
            ) : null}
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
