'use client'

import { Loader2 } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'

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

import { useCopilotAnswer } from '../hooks/use-copilot-answer'
import { copilotAskBodySchema } from '../schemas/copilot.schema'

interface HistoryEntry {
  id: string
  question: string
  subject: string
}

const HISTORY_LIMIT = 10

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function CopilotAnswer() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const answerMutation = useCopilotAnswer()
  const [question, setQuestion] = useState('')
  const [subject, setSubject] = useState('retur')
  const [formError, setFormError] = useState<string | null>(null)
  const [history, setHistory] = useState<HistoryEntry[]>([])
  const previousWorkspaceSlug = useRef<string | undefined>(workspaceSlug)
  const answer = answerMutation.data

  useEffect(() => {
    if (previousWorkspaceSlug.current !== workspaceSlug) {
      previousWorkspaceSlug.current = workspaceSlug
      setHistory([])
      setQuestion('')
      setSubject('retur')
      setFormError(null)
      answerMutation.reset()
    }
  }, [workspaceSlug, answerMutation])

  function askQuestion(nextQuestion: string, nextSubject: string) {
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = copilotAskBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      question: nextQuestion,
      subject: nextSubject,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Pertanyaan tidak valid.')
      return
    }
    setHistory((prev) =>
      [
        { id: crypto.randomUUID(), question: nextQuestion, subject: nextSubject },
        ...prev.filter(
          (entry) => entry.question !== nextQuestion || entry.subject !== nextSubject,
        ),
      ].slice(0, HISTORY_LIMIT),
    )
    answerMutation.mutate({ body: parsed.data, idempotencyKey: crypto.randomUUID() })
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    askQuestion(question, subject)
  }

  function handleHistorySelect(entry: HistoryEntry) {
    setQuestion(entry.question)
    setSubject(entry.subject)
    askQuestion(entry.question, entry.subject)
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

  const showAnswer = answer && !answerMutation.error

  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Copilot"
        description={`Jawaban berbasis bukti dari pengetahuan terbit bisnis ${workspaceQuery.data?.name ?? workspaceSlug}.`}
      />

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_280px]">
        <div className="flex min-w-0 flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Tanya Copilot</CardTitle>
              <CardDescription>
                Jawaban hanya disusun dari versi pengetahuan yang sedang aktif. Sumber yang sudah
                diarsipkan tidak dipakai untuk jawaban baru.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="flex flex-col gap-3">
                {formError ? (
                  <Alert variant="destructive">
                    <AlertTitle>Pertanyaan tidak valid</AlertTitle>
                    <AlertDescription>{formError}</AlertDescription>
                  </Alert>
                ) : null}
                <div className="flex flex-col gap-1.5 sm:max-w-xs">
                  <Label htmlFor="copilot-subject">Subjek</Label>
                  <Input
                    id="copilot-subject"
                    value={subject}
                    onChange={(event) => setSubject(event.target.value)}
                    autoComplete="off"
                    disabled={answerMutation.isPending}
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <Label htmlFor="copilot-question">Pertanyaan</Label>
                  <Textarea
                    id="copilot-question"
                    value={question}
                    onChange={(event) => setQuestion(event.target.value)}
                    placeholder="contoh: Apa kebijakan retur barang?"
                    rows={3}
                    disabled={answerMutation.isPending}
                  />
                </div>
                <div>
                  <Button type="submit" disabled={answerMutation.isPending}>
                    {answerMutation.isPending ? 'Mencari bukti…' : 'Tanya Copilot'}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {answerMutation.error ? (
            <Alert variant="destructive">
              <AlertTitle>Bukti belum cukup untuk menjawab</AlertTitle>
              <AlertDescription>
                {errorMessage(
                  answerMutation.error,
                  'Tidak ada bukti aktif yang dapat dipakai. Terbitkan pengetahuan terkait terlebih dahulu.',
                )}
              </AlertDescription>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="mt-2 self-start"
                disabled={answerMutation.isPending}
                onClick={() => askQuestion(question, subject)}
              >
                Coba lagi
              </Button>
            </Alert>
          ) : null}

          {showAnswer ? (
            <Card>
              <CardHeader>
                <CardTitle className="flex flex-wrap items-center gap-2">
                  Jawaban
                  <Badge variant="secondary">berbasis bukti</Badge>
                </CardTitle>
                <CardDescription>
                  Batasan jawaban: {answer.limit}. {answer.sources.length} sumber aktif dipakai.
                </CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-4">
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{answer.answer}</p>
                <div className="flex flex-col gap-2">
                  <h3 className="text-sm font-medium">Aktivitas bukti</h3>
                  <ol className="flex flex-col gap-1 text-sm text-muted-foreground">
                    <li>Permintaan tervalidasi untuk bisnis aktif.</li>
                    <li>{answer.sources.length} sumber aktif ditemukan dari pengetahuan terbit.</li>
                    <li>{answer.citations.length} sitasi terverifikasi terhadap versi aktif.</li>
                    <li>Jawaban dibatasi hanya dari sumber yang diberikan ({answer.limit}).</li>
                  </ol>
                </div>
                {answer.citations.length > 0 ? (
                  <div className="flex flex-col gap-2">
                    <h3 className="text-sm font-medium">Sitasi</h3>
                    {answer.citations.map((citation) => (
                      <blockquote
                        key={citation.version_id}
                        className="rounded-md border bg-muted/40 p-3 text-sm"
                      >
                        <p className="leading-relaxed">“{citation.quote}”</p>
                        <footer className="mt-1 text-xs text-muted-foreground">
                          Sumber: dokumen {shortId(citation.document_id, 8)}… · versi{' '}
                          {shortId(citation.version_id, 8)}…
                        </footer>
                      </blockquote>
                    ))}
                  </div>
                ) : null}
              </CardContent>
            </Card>
          ) : null}
        </div>

        {history.length > 0 ? (
          <aside aria-label="Percakapan terakhir" className="min-w-0">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Percakapan terakhir</CardTitle>
                <CardDescription>
                  Pilih pertanyaan untuk menjalankan ulang dengan verifikasi sumber terbaru.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="flex flex-col gap-1">
                  {history.map((entry) => (
                    <li key={entry.id}>
                      <button
                        type="button"
                        disabled={answerMutation.isPending}
                        onClick={() => handleHistorySelect(entry)}
                        className="flex w-full flex-col gap-0.5 rounded-md px-3 py-2 text-left text-sm transition-colors hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none disabled:pointer-events-none disabled:opacity-50"
                      >
                        <span className="line-clamp-2 leading-snug">{entry.question}</span>
                        <span className="text-xs text-muted-foreground">{entry.subject}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </aside>
        ) : null}
      </div>
    </main>
  )
}
