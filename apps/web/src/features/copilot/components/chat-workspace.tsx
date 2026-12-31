'use client'

import {
  ArrowUp,
  Paperclip,
  ChartNoAxesCombined,
  Copy,
  FileText,
  LoaderCircle,
  RotateCcw,
  Sparkles,
  Square,
  SquarePen,
  TrendingUp,
} from 'lucide-react'
import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import { MarkdownContent } from '@/components/shared/markdown-content'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'
import { KnowledgeUpload } from '@/features/knowledge/components/knowledge-upload'
import { useConversation } from '../hooks/use-conversation'
import { project, type HistoryData, type Run } from '../run'
import { ApprovalCards } from './approval-cards'
import { MessageFeedback } from './message-feedback'
import { RunPanel } from './run-panel'
import { ConversationHistory } from './conversation-history'

const suggestions = [
  { label: 'Omzet hari ini', question: 'Berapa omzet hari ini?', icon: ChartNoAxesCombined },
  { label: 'Simulasi harga', question: 'Simulasikan kenaikan harga 10%', icon: TrendingUp },
  { label: 'Usulan harga', question: 'Tampilkan usulan harga', icon: FileText },
  { label: 'Kebijakan retur', question: 'Apa syarat retur?', icon: FileText },
]

function Turn({
  run,
  retry,
  inspect,
  rate,
}: {
  rate: ReturnType<typeof useConversation>['rate']
  run: Run
  retry: () => void
  inspect: () => void
}) {
  const { events, text } = project(run.id, run.events)
  const facts = events.find((e) => e.kind === 'tool.completed' && e.payload.id === 'facts')?.payload
  const citations = Array.isArray(facts?.sources) ? facts.sources : []
  const activity = events.filter((e) => e.kind.endsWith('.started') && e.payload.label)
  return (
    <article className="space-y-5 [overflow-wrap:anywhere]">
      <p className="ml-auto w-fit max-w-[88%] rounded-2xl rounded-br-sm bg-muted px-5 py-3 whitespace-pre-wrap">
        {run.question}
      </p>
      <div className="flex items-start gap-3">
        <Sparkles className="mt-1 size-5 shrink-0 text-brand-orange" />
        <div className="min-w-0 flex-1 space-y-3">
          {activity.length > 0 && (
            <details className="text-xs text-muted-foreground">
              <summary className="cursor-pointer">{activity.length} aktivitas</summary>
              {activity.map((event) => (
                <p key={event.seq} className="mt-2 border-l pl-3">
                  {String(event.payload.label)} ·{' '}
                  {events.some(
                    (e) => e.payload.id === event.payload.id && e.kind.endsWith('.completed'),
                  )
                    ? 'Selesai'
                    : run.status === 'running'
                      ? 'Berjalan'
                      : 'Terhenti'}
                </p>
              ))}
            </details>
          )}
          {typeof facts?.revenue === 'number' && (
            <section
              aria-label="Omzet terverifikasi"
              className="border-l-2 border-brand-orange pl-4"
            >
              <p className="text-sm text-muted-foreground">
                Omzet · {String(facts.day)} · {String(facts.timezone)}
              </p>
              <p className="my-1 text-2xl font-semibold tabular-nums">
                Rp{facts.revenue.toLocaleString('id-ID')}
              </p>
              {facts.has_fulfilled_orders === false && (
                <p className="text-sm">Belum ada pesanan terpenuhi pada periode ini.</p>
              )}
              <p className="text-xs text-muted-foreground">
                {String(facts.basis ?? 'Total pesanan yang telah dipenuhi.')}
              </p>
            </section>
          )}
          {run.revision_of && (
            <p className="text-xs font-medium text-muted-foreground">
              Revisi jawaban · sumber diperiksa ulang
            </p>
          )}
          {text && (
            <MarkdownContent allowImages={false} content={text} className="text-[15px] leading-7" />
          )}
          {events.some((e) => e.kind === 'standard.checked') && (
            <Link className="text-sm underline" href="/memory">
              Tinjau Standar Bisnis
            </Link>
          )}
          <ApprovalCards run={run} />
          {run.status === 'running' && (
            <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
              <LoaderCircle className="size-4 motion-safe:animate-spin" />
              {text ? 'Menulis jawaban…' : 'Memeriksa data…'}
            </p>
          )}
          {citations.map((source) => (
            <blockquote
              key={source.version_id}
              className="border-l-2 border-brand-orange pl-3 text-sm text-muted-foreground"
            >
              <strong className="mb-1 block text-xs">
                {String(facts?.subject)} · Sumber aktif saat dijawab
              </strong>
              {source.quote}
            </blockquote>
          ))}
          {run.status === 'failed' && (
            <p role="alert">Jawaban belum selesai. Periksa akses dan coba lagi.</p>
          )}
          {run.status === 'cancelled' && <p>Jawaban dihentikan.</p>}
          {run.status !== 'running' && (
            <div className="flex flex-wrap items-center gap-1 text-muted-foreground">
              {run.status === 'completed' && text && (
                <MessageFeedback
                  initial={run.feedback ?? undefined}
                  save={(value) => rate(run.id, value)}
                  revise={retry}
                />
              )}

              <Button variant="ghost" size="sm" onClick={inspect}>
                Lihat proses
              </Button>
              {text && (
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Salin jawaban"
                  onClick={async () => {
                    await navigator.clipboard.writeText(text)
                    toast.success('Jawaban disalin')
                  }}
                >
                  <Copy />
                </Button>
              )}
              <Button variant="ghost" size="icon" aria-label="Jawab ulang" onClick={retry}>
                <RotateCcw />
              </Button>
            </div>
          )}
        </div>
      </div>
    </article>
  )
}

export function ChatWorkspace({ initial }: { initial: HistoryData }) {
  const chat = useConversation(initial)
  const workspace = useCurrentWorkspace().data?.workspace_slug
  const [upload, setUpload] = useState(false)
  const [draft, setDraft] = useState('')
  const list = useRef<HTMLDivElement>(null)
  const follow = useRef(true)
  const runs = chat.runs.filter((r) => r.conversation_id === chat.active)
  const current = runs.at(-1)
  const [panel, setPanel] = useState<{ id: string; open: boolean }>()
  const inspected = panel ? runs.find((r) => r.id === panel.id) : current
  const expanded =
    inspected && (panel?.open ?? /simulasi|bandingkan|strategi kompleks/i.test(inspected.question))
  const title =
    chat.metadata[chat.active]?.title ?? runs[0]?.question.slice(0, 65) ?? 'Percakapan baru'
  function select(id: string) {
    follow.current = true
    setPanel(undefined)
    chat.setActive(id)
    setDraft('')
  }
  useEffect(() => {
    if (list.current && follow.current) list.current.scrollTop = list.current.scrollHeight
  }, [current])
  function submit(value: string, revisionOf?: string) {
    if (chat.busy || !value.trim()) return
    follow.current = true
    setDraft('')
    setPanel(undefined)
    void chat.send(value, revisionOf)
  }
  return (
    <RunPanel
      send={submit}
      run={expanded ? inspected : undefined}
      close={() => current && setPanel({ id: current.id, open: false })}
    >
      <div className="flex h-14 shrink-0 items-center gap-2 border-b px-4 sm:px-7">
        <h1 className="mr-auto truncate text-sm font-semibold">{title}</h1>
        {current && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setPanel({ id: current.id, open: true })}
          >
            Kanvas
          </Button>
        )}
        <ConversationHistory
          runs={chat.runs}
          active={chat.active}
          metadata={chat.metadata}
          onSelect={select}
          onChange={chat.change}
        />
        <Button variant="ghost" onClick={() => select('')} aria-label="Percakapan baru">
          <SquarePen />
          <span className="hidden sm:inline">Baru</span>
        </Button>
      </div>
      <div
        ref={list}
        className="min-h-0 flex-1 overflow-y-auto"
        onScroll={(e) => {
          const el = e.currentTarget
          follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 96
        }}
      >
        {runs.length === 0 ? (
          <div className="mx-auto flex min-h-full max-w-3xl flex-col items-center justify-center gap-5 px-5 py-10 text-center">
            <Sparkles className="size-10 text-brand-orange" strokeWidth={1.5} />
            <h2 className="font-heading text-3xl font-semibold tracking-tight sm:text-4xl">
              Apa yang ingin kamu bahas?
            </h2>
            <div className="mt-3 flex flex-wrap justify-center gap-2">
              {suggestions.map(({ label, question, icon: Icon }) => (
                <Button
                  key={label}
                  variant="outline"
                  className="h-10 rounded-full px-4"
                  onClick={() => submit(question)}
                >
                  <Icon />
                  {label}
                </Button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-[840px] space-y-9 px-4 py-7 sm:px-7">
            {runs.map((run) => (
              <Turn
                inspect={() => setPanel({ id: run.id, open: true })}
                key={run.id}
                run={run}
                rate={chat.rate}
                retry={() => submit(run.question, run.status === 'completed' ? run.id : undefined)}
              />
            ))}
          </div>
        )}
      </div>
      <div className="mx-auto w-full max-w-[840px] px-4 pb-4 sm:px-7">
        {chat.error && (
          <p role="alert" className="mb-2 text-sm">
            {chat.error}
          </p>
        )}
        <form
          className="rounded-2xl border bg-background p-3 shadow-sm focus-within:border-brand-orange"
          onSubmit={(e) => {
            e.preventDefault()
            submit(draft)
          }}
        >
          <textarea
            rows={2}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            maxLength={2000}
            aria-label="Pertanyaan"
            placeholder="Tanyakan tentang usahamu…"
            className="w-full resize-none px-2 pt-1 text-[15px] outline-none"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault()
                submit(draft)
              }
            }}
          />
          <div className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-2 px-2 text-xs text-muted-foreground">
              {
                <Dialog open={upload} onOpenChange={setUpload}>
                  <DialogTrigger asChild>
                    <Button
                      type="button"
                      size="icon"
                      variant="ghost"
                      aria-label="Tambahkan dokumen"
                    >
                      <Paperclip />
                    </Button>
                  </DialogTrigger>
                  <DialogContent
                    className="max-h-[85dvh] overflow-auto"
                    onSubmit={(e) => e.stopPropagation()}
                  >
                    <DialogTitle>Tambahkan sumber</DialogTitle>
                    <DialogDescription>
                      Berkas yang diterbitkan tersimpan di Pengetahuan bisnis. Tinjau isinya sebelum
                      menerbitkan.
                    </DialogDescription>
                    {workspace ? (
                      <KnowledgeUpload
                        workspaceSlug={workspace}
                        onPublished={(subject) => {
                          setDraft((value) =>
                            value ? value + ' (' + subject + ')' : 'Jelaskan ' + subject,
                          )
                          setUpload(false)
                        }}
                      />
                    ) : (
                      <p>Bisnis belum tersedia.</p>
                    )}
                  </DialogContent>
                </Dialog>
              }
              <Sparkles className="size-4 text-brand-orange" />
              OXII Copilot
            </span>
            {chat.busy ? (
              <Button
                type="button"
                size="icon"
                className="rounded-full"
                aria-label="Hentikan"
                onClick={chat.stop}
              >
                <Square />
              </Button>
            ) : (
              <Button
                type="submit"
                size="icon"
                className="rounded-full bg-brand-orange text-black"
                aria-label="Tanya Copilot"
                disabled={!draft.trim()}
              >
                <ArrowUp />
              </Button>
            )}
          </div>
        </form>
        <p className="mt-2 text-center text-xs text-muted-foreground">
          Periksa kembali angka dan sumber sebelum mengambil keputusan.
        </p>
      </div>
    </RunPanel>
  )
}
