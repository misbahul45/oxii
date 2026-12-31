import { z } from 'zod'

export const eventSchema = z.object({
  version: z.literal(1),
  seq: z.number().int().positive(),
  run_id: z.string(),
  at: z.string(),
  kind: z.string(),
  payload: z.record(z.string(), z.unknown()),
})

export type RunEvent = z.infer<typeof eventSchema>
export type Feedback = { rating: 'up' | 'down'; reason: string; comment: string }
export type Run = {
  decisions?: Record<string, { status: 'approved' | 'executed'; expires_at: string }>
  feedback?: Feedback | null
  revision_of?: string
  id: string
  conversation_id: string
  question: string
  created_at: string
  status: string
  events: RunEvent[]
}

export function project(id: string, input: RunEvent[]) {
  const events: RunEvent[] = []
  let text = ''
  let status = 'running'
  for (const event of input.filter((item) => item.run_id === id).sort((a, b) => a.seq - b.seq)) {
    if (event.seq !== events.length + 1 || status !== 'running') continue
    events.push(event)
    if (event.kind === 'assistant.text.delta' && typeof event.payload.text === 'string') {
      text += event.payload.text
    }
    if (['run.completed', 'run.failed', 'run.cancelled'].includes(event.kind)) {
      status = event.kind.slice(4)
    }
  }
  return { text, status, events }
}

export type HistoryData = {
  runs: Run[]
  metadata: Record<string, { title: string; archived: boolean }>
}
