import { useRef, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Check, TriangleAlert } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { BffError, bffRequest } from '@/lib/api/bff-client'
import { propose, revisionSchema, type Draft, type Plan, type RecordVersion } from './plans'
import { date, feature, TermsList } from './display'

type EditProps = {
  plan: Plan
  close: () => void
  reload: () => void
  apply: (revision: RecordVersion) => void
}

export function Editor({ plan, reload, apply, close }: EditProps) {
  const active = plan.active
  const [draft, setDraft] = useState<Draft>(() => ({
    price: active.price,
    date: new Date().toISOString().slice(0, 10),
    reason: '',
    limits: { ...active.limits },
  }))
  const [result, setResult] = useState<ReturnType<typeof propose>>()
  const stored = useRef({ ...draft.limits })
  const panel = useRef<HTMLDivElement>(null)
  const review = result?.ok ? result.body : null
  const [pending, setPending] = useState(false)
  const [failure, setFailure] = useState('')
  const retryKey = useRef('')
  const invalid = result && !result.ok ? result : null
  const fields = (key: string) => ({
    id: key,
    'aria-invalid': invalid?.field === key,
    'aria-describedby': invalid?.field === key ? 'edit-error' : undefined,
  })
  function update(partial: Partial<Draft>) {
    setDraft({ ...draft, ...partial })
    setResult(undefined)
  }
  function changeLimit(key: string, value: string | null) {
    if (value !== null) stored.current[key] = value
    update({ limits: { ...draft.limits, [key]: value } })
  }
  async function confirm() {
    if (!review || pending) return
    retryKey.current ||= crypto.randomUUID()
    setPending(true)
    try {
      const data = await bffRequest<unknown>('/bff/plans', {
        method: 'POST',
        headers: { 'Idempotency-Key': retryKey.current },
        body: review,
      })
      apply(revisionSchema.parse(data))
    } catch (error) {
      if (error instanceof BffError && error.status === 409) {
        reload()
      } else if (error instanceof BffError && error.status < 500 && error.status !== 408) {
        retryKey.current = ''
        setResult({ ok: false, field: 'plan', error: error.message })
        setFailure('')
      } else {
        setFailure('The server did not confirm this change. Retry to check the same request.')
      }
    } finally {
      setPending(false)
    }
  }
  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const decision = propose(plan, draft, new Date().toISOString().slice(0, 10))
    setResult(decision)
    requestAnimationFrame(() => {
      const target = decision.ok
        ? 'edit-title'
        : decision.field === 'plan'
          ? 'edit-error'
          : decision.field
      const control = document.getElementById(target)
      control?.focus({ preventScroll: true })
      if (decision.ok && panel.current) panel.current.scrollTop = 0
      else control?.scrollIntoView?.({ block: 'nearest', behavior: 'instant' })
    })
  }
  return (
    <Dialog open onOpenChange={(open) => !open && !pending && close()}>
      <DialogContent
        className="flex max-h-[94dvh] flex-col gap-0 overflow-hidden p-0 sm:max-w-lg"
        onOpenAutoFocus={(e) => {
          e.preventDefault()
          document.getElementById('edit-title')?.focus({ preventScroll: true })
        }}
      >
        <DialogHeader className="shrink-0 border-b px-5 py-4 pr-9 sm:px-6">
          <DialogTitle className="font-heading text-xl font-bold tracking-tight">
            <span id="edit-title" tabIndex={-1} className="outline-none">
              {review ? 'Review changes' : `Edit ${plan.name}`}
            </span>
          </DialogTitle>
          <DialogDescription>
            {review
              ? `${plan.name} · Version ${active.version} to ${active.version + 1}`
              : 'Review the new terms before publishing a version.'}
          </DialogDescription>
        </DialogHeader>
        {failure && (
          <p className="mx-5 mt-3 text-sm text-destructive" role="alert">
            {failure}
          </p>
        )}
        {invalid && (
          <p
            id="edit-error"
            role="alert"
            tabIndex={-1}
            className="mx-5 mt-3 flex shrink-0 items-center gap-2 rounded-lg border border-destructive/40 bg-destructive/5 p-3 text-sm text-foreground sm:mx-6"
          >
            <TriangleAlert className="size-4 shrink-0 text-destructive" aria-hidden="true" />
            {invalid.error}
          </p>
        )}
        <div className="min-h-0 overflow-y-auto px-5 py-4 sm:px-6" ref={panel}>
          {review ? (
            <div className="space-y-5">
              <div>
                <h3 className="mb-2 font-semibold">Monthly changes</h3>
                <TermsList terms={draft} previous={active} />
              </div>
              <div className="space-y-1">
                <h3 className="font-semibold">Effective date</h3>
                <p>
                  {review.effective_at ? `${date(review.effective_at)} · 00:00 UTC` : 'Immediately'}
                </p>
              </div>
              <div className="space-y-1">
                <h3 className="font-semibold">Reason for change</h3>
                <p className="break-words whitespace-pre-wrap">{review.reason}</p>
              </div>
              <p className="rounded-lg border bg-foreground/[.025] p-3 text-[13px] text-muted-foreground">
                This publishes a new version. Previous prices remain in the history. Account roles
                stay the same.
              </p>
            </div>
          ) : (
            <form noValidate onSubmit={handleSubmit} id="edit" className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="price">Monthly price (IDR)</Label>
                  <Input
                    {...fields('price')}
                    inputMode="numeric"
                    className="h-10"
                    disabled={plan.code === 'TRIAL'}
                    value={draft.price}
                    onChange={(e) => update({ price: e.target.value })}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="date">Effective date (UTC)</Label>
                  <Input
                    {...fields('date')}
                    placeholder="YYYY-MM-DD"
                    className="h-10"
                    value={draft.date}
                    onChange={(e) => update({ date: e.target.value })}
                  />
                </div>
              </div>
              <p className="text-xs text-muted-foreground">
                Use YYYY-MM-DD. Changes dated today take effect immediately.
              </p>
              <fieldset className="min-w-0 border-y">
                <legend className="sr-only">Feature access and monthly limits</legend>
                <div
                  aria-hidden="true"
                  className="flex justify-between pt-3 pb-1 text-xs text-muted-foreground"
                >
                  <span>Feature access</span>
                  <span>Monthly limit</span>
                </div>
                {Object.keys(draft.limits).map((key) => {
                  const value = draft.limits[key] ?? null
                  return (
                    <div key={key} className="flex items-center gap-2 py-2">
                      <Switch
                        className="after:inset-x-0"
                        id={`toggle-${key}`}
                        aria-label={feature(key).label}
                        checked={value !== null}
                        onCheckedChange={(on) =>
                          changeLimit(key, on ? (stored.current[key] ?? '') : null)
                        }
                      />
                      <Label
                        className="min-w-0 flex-1 cursor-pointer leading-5"
                        htmlFor={`toggle-${key}`}
                      >
                        {feature(key).label}
                      </Label>
                      {value === null ? (
                        <span className="flex h-10 items-center text-muted-foreground">Off</span>
                      ) : (
                        <Input
                          {...fields(key)}
                          inputMode="numeric"
                          placeholder="Limit"
                          aria-label={`${feature(key).label} limit`}
                          className="h-10 w-24 shrink-0 text-right tabular-nums sm:w-36"
                          value={value}
                          onChange={(e) => changeLimit(key, e.target.value)}
                        />
                      )}
                    </div>
                  )
                })}
              </fieldset>
              <div className="space-y-2">
                <Label htmlFor="reason">Reason for change</Label>
                <Textarea
                  {...fields('reason')}
                  aria-required="true"
                  rows={2}
                  maxLength={180}
                  className="min-h-16 resize-none"
                  value={draft.reason}
                  placeholder="Describe why this plan is changing."
                  onChange={(e) => update({ reason: e.target.value })}
                />
              </div>
            </form>
          )}
        </div>
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t px-4 py-3 sm:px-6">
          {review ? (
            <>
              <Button
                variant="ghost"
                disabled={pending || !!failure}
                className="h-10"
                onClick={() => {
                  setResult(undefined)
                  requestAnimationFrame(() => document.getElementById('edit-title')?.focus())
                }}
              >
                <ArrowLeft aria-hidden="true" />
                Back
              </Button>
              <Button className="h-10 font-semibold" disabled={pending} onClick={confirm}>
                <Check aria-hidden="true" />
                {pending ? 'Saving…' : failure ? 'Retry' : 'Confirm changes'}
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" className="h-10" onClick={close}>
                Cancel
              </Button>
              <Button className="h-10 font-semibold" type="submit" form="edit">
                Review changes
                <ArrowRight aria-hidden="true" />
              </Button>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}
