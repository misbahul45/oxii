'use client'

import { ThumbsDown, ThumbsUp } from 'lucide-react'
import { useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import type { Feedback } from '../run'

export type MessageFeedbackProps = {
  initial?: Feedback
  save: (value: Feedback | null) => Promise<void>
  revise: () => void
}

const reasons = [
  'Perhitungan salah',
  'Data tidak akurat',
  'Terlalu panjang',
  'Kurang detail',
  'Lainnya',
] as const
const ratings = [
  { value: 'up', label: 'Membantu', icon: ThumbsUp },
  { value: 'down', label: 'Kurang membantu', icon: ThumbsDown },
] as const

function emptyFeedback(rating: Feedback['rating']): Feedback {
  return { rating, reason: '', comment: '' }
}

export function MessageFeedback({ initial, save, revise }: MessageFeedbackProps) {
  const [value, setValue] = useState<Feedback | null>(initial ?? null)
  const [saved, setSaved] = useState<Feedback | null>(initial ?? null)
  const [draft, setDraft] = useState<Feedback>(initial ?? emptyFeedback('down'))
  const [editing, setEditing] = useState(false)
  const [pending, setPending] = useState(false)
  const [failure, setFailure] = useState<{ value: Feedback | null } | null>(null)
  const flight = useRef(false)

  async function persist(next: Feedback | null) {
    if (flight.current) return
    flight.current = true
    setPending(true)
    setFailure(null)
    setValue(next)
    try {
      await save(next)
      setSaved(next)
      setValue(next)
      if (next) setDraft(next)
      setEditing(false)
    } catch {
      setValue(saved)
      setFailure({ value: next })
    } finally {
      flight.current = false
      setPending(false)
    }
  }

  function choose(rating: Feedback['rating']) {
    if (value?.rating === rating) {
      setEditing(false)
      void persist(null)
      return
    }
    if (rating === 'down') {
      const next = emptyFeedback('down')
      setDraft(next)
      setValue(next)
      setEditing(true)
      setFailure(null)
      return
    }
    setEditing(false)
    void persist(emptyFeedback('up'))
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const next = { ...draft, rating: 'down' as const, comment: draft.comment.slice(0, 1000) }
    setDraft(next)
    void persist(next)
  }

  function cancel() {
    setEditing(false)
    setValue(saved)
    setDraft(saved ?? emptyFeedback('down'))
    setFailure(null)
  }

  return (
    <TooltipProvider>
      <div className="space-y-2">
        <div className="flex flex-wrap items-center gap-1">
          {ratings.map(({ value: rating, label, icon: Icon }) => (
            <Tooltip key={rating}>
              <TooltipTrigger asChild>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  aria-label={label}
                  aria-pressed={value?.rating === rating}
                  title={label}
                  disabled={pending}
                  className={value?.rating === rating ? 'bg-muted text-foreground' : ''}
                  onClick={() => choose(rating)}
                >
                  <Icon aria-hidden="true" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>{label}</TooltipContent>
            </Tooltip>
          ))}
          {saved && !editing && !pending ? (
            <Button type="button" variant="ghost" size="sm" onClick={revise}>
              Perbaiki jawaban
            </Button>
          ) : null}
          {pending ? (
            <span role="status" className="px-2 text-xs text-muted-foreground">
              Menyimpan…
            </span>
          ) : null}
        </div>

        {editing ? (
          <form
            aria-label="Masukan untuk jawaban"
            className="space-y-3 rounded-lg border p-3"
            onSubmit={submit}
          >
            <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
              <label className="space-y-1 text-xs">
                <span>Alasan (opsional)</span>
                <select
                  name="reason"
                  aria-label="Alasan (opsional)"
                  className="h-8 w-full rounded-md border border-input bg-background px-2 text-sm"
                  value={draft.reason}
                  disabled={pending}
                  onChange={(event) =>
                    setDraft((current) => ({ ...current, reason: event.target.value }))
                  }
                >
                  <option value="">Pilih alasan</option>
                  {reasons.map((reason) => (
                    <option key={reason} value={reason}>
                      {reason}
                    </option>
                  ))}
                </select>
              </label>
              <label className="space-y-1 text-xs">
                <span>Komentar (opsional)</span>
                <Textarea
                  name="comment"
                  aria-label="Komentar (opsional)"
                  rows={2}
                  maxLength={1000}
                  value={draft.comment}
                  disabled={pending}
                  className="min-h-16 text-sm"
                  onChange={(event) =>
                    setDraft((current) => ({
                      ...current,
                      comment: event.target.value.slice(0, 1000),
                    }))
                  }
                />
                <span className="block text-right text-muted-foreground">
                  {draft.comment.length}/1000
                </span>
              </label>
            </div>
            <div className="flex gap-2">
              <Button type="submit" size="sm" disabled={pending}>
                Kirim masukan
              </Button>
              <Button type="button" variant="ghost" size="sm" disabled={pending} onClick={cancel}>
                Batal
              </Button>
            </div>
          </form>
        ) : null}

        {failure ? (
          <div role="alert" className="flex flex-wrap items-center gap-2 text-xs text-destructive">
            <span>Masukan belum disimpan.</span>
            <Button
              type="button"
              variant="ghost"
              size="xs"
              disabled={pending}
              onClick={() => void persist(failure.value)}
            >
              Coba lagi
            </Button>
          </div>
        ) : null}
      </div>
    </TooltipProvider>
  )
}
