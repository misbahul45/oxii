'use client'

import { Archive, ArchiveRestore, History, MoreHorizontal, Pencil, Search } from 'lucide-react'
import { useMemo, useState } from 'react'

import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'
import { cn } from '@/lib/utils'

import type { Run } from '../run'

interface ConversationMeta {
  title: string
  archived: boolean
}

interface ConversationHistoryProps {
  runs: Run[]
  metadata: Record<string, ConversationMeta>
  active: string
  onSelect: (id: string) => void
  onChange: (id: string, title: string, archived: boolean) => Promise<void>
}

interface HistoryEntry {
  id: string
  title: string
  archived: boolean
  latestAt: string
}

function buildEntries(runs: Run[], metadata: Record<string, ConversationMeta>): HistoryEntry[] {
  const groups = new Map<string, Run[]>()
  for (const run of runs) {
    const id = run.conversation_id.trim()
    if (!id) continue
    const list = groups.get(id)
    if (list) list.push(run)
    else groups.set(id, [run])
  }
  const entries: HistoryEntry[] = []
  for (const [id, group] of groups) {
    const sorted = [...group].sort((a, b) => a.created_at.localeCompare(b.created_at))
    const first = sorted[0]
    const latest = sorted[sorted.length - 1]
    const meta = metadata[id]
    const autoTitle = first?.question.trim() ?? ''
    entries.push({
      id,
      title: meta?.title.trim() || autoTitle || 'Tanpa judul',
      archived: meta?.archived ?? false,
      latestAt: latest?.created_at ?? '',
    })
  }
  return entries.sort((a, b) => b.latestAt.localeCompare(a.latestAt))
}

export function ConversationHistory({
  runs,
  metadata,
  active,
  onSelect,
  onChange,
}: ConversationHistoryProps) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [renameTarget, setRenameTarget] = useState<HistoryEntry | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [pending, setPending] = useState(false)

  const entries = useMemo(() => buildEntries(runs, metadata), [runs, metadata])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return entries
    return entries.filter((entry) => entry.title.toLowerCase().includes(q))
  }, [entries, query])

  async function handleRename() {
    if (!renameTarget || pending) return
    const title = renameValue.trim()
    if (!title) return
    setPending(true)
    try {
      await onChange(renameTarget.id, title, renameTarget.archived)
      setRenameTarget(null)
    } finally {
      setPending(false)
    }
  }

  async function handleToggleArchive(entry: HistoryEntry) {
    if (pending) return
    setPending(true)
    try {
      await onChange(entry.id, entry.title, !entry.archived)
    } finally {
      setPending(false)
    }
  }

  function startRename(entry: HistoryEntry) {
    setRenameTarget(entry)
    setRenameValue(entry.title)
  }

  return (
    <>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetTrigger asChild>
          <Button type="button" variant="ghost" size="sm" aria-label="Buka riwayat percakapan">
            <History aria-hidden="true" />
            <span className="hidden sm:inline">Riwayat</span>
          </Button>
        </SheetTrigger>
        <SheetContent side="left" className="flex w-[min(90vw,360px)] flex-col gap-0 p-0">
          <SheetHeader className="border-b px-4 py-4">
            <SheetTitle>Riwayat Percakapan</SheetTitle>
            <SheetDescription>
              Pilih percakapan untuk melanjutkan atau kelola riwayat.
            </SheetDescription>
          </SheetHeader>
          <div className="px-4 py-3">
            <div className="relative">
              <Search
                className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Cari percakapan…"
                aria-label="Cari percakapan"
                className="pl-9"
              />
            </div>
          </div>
          <ScrollArea className="min-h-0 flex-1">
            {filtered.length === 0 ? (
              <p className="px-4 py-10 text-center text-sm text-muted-foreground">
                {query ? 'Tidak ada percakapan yang cocok.' : 'Belum ada riwayat percakapan.'}
              </p>
            ) : (
              <ul className="flex flex-col gap-0.5 px-2 pb-4">
                {filtered.map((entry) => {
                  const isActive = entry.id === active
                  return (
                    <li key={entry.id}>
                      <div
                        className={cn(
                          'group flex items-center gap-1 rounded-lg py-0.5 pr-1 pl-1 transition-colors',
                          isActive ? 'bg-accent text-accent-foreground' : 'hover:bg-muted',
                          entry.archived && !isActive && 'opacity-60',
                        )}
                      >
                        <button
                          type="button"
                          onClick={() => {
                            onSelect(entry.id)
                            setOpen(false)
                          }}
                          aria-current={isActive ? 'true' : undefined}
                          className="flex min-w-0 flex-1 flex-col gap-0.5 rounded-md px-2 py-1.5 text-left text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
                        >
                          <span className="line-clamp-2 leading-snug break-words">
                            {entry.title}
                          </span>
                          {entry.archived ? (
                            <span className="text-xs text-muted-foreground">Diarsipkan</span>
                          ) : null}
                        </button>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-xs"
                              aria-label={`Opsi untuk ${entry.title}`}
                              className="shrink-0 opacity-0 group-hover:opacity-100 focus-visible:opacity-100 data-[state=open]:opacity-100"
                            >
                              <MoreHorizontal aria-hidden="true" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onSelect={() => startRename(entry)}>
                              <Pencil aria-hidden="true" />
                              Ganti nama
                            </DropdownMenuItem>
                            {entry.archived ? (
                              <DropdownMenuItem
                                onSelect={() => void handleToggleArchive(entry)}
                                disabled={pending}
                              >
                                <ArchiveRestore aria-hidden="true" />
                                Pulihkan
                              </DropdownMenuItem>
                            ) : (
                              <DropdownMenuItem
                                onSelect={() => void handleToggleArchive(entry)}
                                disabled={pending}
                              >
                                <Archive aria-hidden="true" />
                                Arsipkan
                              </DropdownMenuItem>
                            )}
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
          </ScrollArea>
        </SheetContent>
      </Sheet>

      <Dialog
        open={renameTarget !== null}
        onOpenChange={(nextOpen) => {
          if (!nextOpen) setRenameTarget(null)
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Ganti nama percakapan</DialogTitle>
            <DialogDescription>
              Beri nama yang mudah diingat untuk percakapan ini.
            </DialogDescription>
          </DialogHeader>
          <Input
            value={renameValue}
            onChange={(event) => setRenameValue(event.target.value)}
            placeholder="Judul percakapan"
            aria-label="Judul percakapan"
            maxLength={200}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                void handleRename()
              }
            }}
          />
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setRenameTarget(null)}
              disabled={pending}
            >
              Batal
            </Button>
            <Button
              type="button"
              onClick={() => void handleRename()}
              disabled={pending || !renameValue.trim()}
            >
              {pending ? 'Menyimpan…' : 'Simpan'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}
