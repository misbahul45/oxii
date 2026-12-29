'use client'

import { useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { BffError, bffRequest } from '@/lib/api/bff-client'

type Answer = { answer: string; citations: { version_id: string; quote: string }[] }
type Source = { content: string; version: number; subject: string }

export function EvidenceForm() {
  const [pending, setPending] = useState(false)
  const [answer, setAnswer] = useState<Answer>()
  const [source, setSource] = useState<Source>()
  const [error, setError] = useState('')
  const [workspace, setWorkspace] = useState('')
  const requestKey = useRef('')

  function clear() {
    setAnswer(undefined)
    setSource(undefined)
    setError('')
    requestKey.current = ''
  }

  async function request(versionId?: string, fields?: FormData) {
    if (pending) return
    setPending(true)
    setSource(undefined)
    setError('')
    if (!versionId) setAnswer(undefined)
    requestKey.current ||= crypto.randomUUID()
    const headers = { 'Idempotency-Key': versionId ? crypto.randomUUID() : requestKey.current }
    try {
      if (versionId) {
        setSource(
          await bffRequest<Source>('/bff/copilot', {
            method: 'POST',
            headers,
            body: { workspace_slug: workspace, version_id: versionId },
          }),
        )
      } else {
        const result = await bffRequest<Answer>('/bff/copilot', {
          method: 'POST',
          headers,
          body: {
            workspace_slug: workspace,
            question: fields?.get('question'),
            subject: fields?.get('subject'),
          },
        })
        setAnswer(result)
        requestKey.current = ''
      }
    } catch (cause) {
      setAnswer(undefined)
      if (cause instanceof BffError && cause.status < 500) requestKey.current = ''
      setError(
        cause instanceof BffError && cause.status === 403
          ? 'Periksa nama workspace dan izin akun Anda.'
          : 'Jawaban belum dapat diverifikasi. Periksa topik dan sumber aktif, lalu coba lagi.',
      )
    } finally {
      setPending(false)
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void request(undefined, new FormData(event.currentTarget))
  }

  return (
    <section className="mt-6 space-y-4 border-t pt-6" aria-labelledby="evidence-title">
      <h2 id="evidence-title" className="text-lg font-semibold">
        Tanya dokumen aktif
      </h2>
      <form onSubmit={submit} onChange={clear}>
        <fieldset disabled={pending} className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="workspace">Workspace</Label>
            <Input
              id="workspace"
              required
              maxLength={100}
              placeholder="oxii-lab"
              value={workspace}
              onChange={(event) => setWorkspace(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="subject">Topik dokumen</Label>
            <Input id="subject" name="subject" required maxLength={150} defaultValue="retur" />
          </div>
          <div className="space-y-2 sm:col-span-2">
            <Label htmlFor="question">Pertanyaan</Label>
            <Input
              id="question"
              name="question"
              required
              minLength={3}
              maxLength={1000}
              placeholder="Apa syarat retur?"
            />
          </div>
          <Button type="submit" className="w-fit">
            {pending ? 'Memeriksa…' : 'Tanya Copilot'}
          </Button>
        </fieldset>
      </form>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <div aria-live="polite" className="space-y-2 wrap-anywhere">
        {answer && (
          <>
            <p>{answer.answer}</p>
            <p className="text-sm text-muted-foreground">
              Jawaban terbatas pada dokumen aktif untuk topik ini.
            </p>
            {answer.citations.map((citation, index) => (
              <Button
                key={citation.version_id}
                variant="outline"
                disabled={pending}
                onClick={() => void request(citation.version_id)}
              >
                Buka sumber {index + 1}
              </Button>
            ))}
          </>
        )}
        {source && (
          <blockquote className="border-l-2 pl-4">
            <p className="text-sm font-medium">
              {source.subject} · Versi {source.version}
            </p>
            <p className="whitespace-pre-wrap">{source.content}</p>
          </blockquote>
        )}
      </div>
    </section>
  )
}
