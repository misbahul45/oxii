import { expect, test } from 'vitest'
import { consumeEvents } from './stream'
import { project, type RunEvent } from './run'

test('replays out of order deltas once and ignores foreign runs and gaps', () => {
  const event = (seq: number, text: string, run_id = 'a'): RunEvent => ({
    version: 1,
    run_id,
    seq,
    kind: 'assistant.text.delta',
    at: '2026-01-01',
    payload: { text },
  })
  const events = [
    event(2, 'b'),
    event(1, 'a'),
    event(2, 'b'),
    event(3, 'x', 'other'),
    event(4, 'd'),
  ]
  expect(project('a', events).text).toBe('ab')
  expect(project('a', [...events, event(3, 'c')]).text).toBe('abcd')
})

test('preserves split Unicode and validates event versions before projection', async () => {
  const frame = {
    version: 1,
    seq: 1,
    run_id: 'a',
    at: 'now',
    kind: 'assistant.text.delta',
    payload: { text: 'Rp 50 • laba' },
  }
  const end = { ...frame, seq: 2, kind: 'run.completed', payload: {} }
  const response = (version: number) =>
    new Response(
      new ReadableStream({
        start(controller) {
          const bytes = new TextEncoder().encode(
            'data: ' +
              JSON.stringify({ ...frame, version }) +
              '\n\ndata: ' +
              JSON.stringify(end) +
              '\n\n',
          )
          for (const byte of bytes) controller.enqueue(Uint8Array.of(byte))
          controller.close()
        },
      }),
      { headers: { 'content-type': 'text/event-stream' } },
    )
  const events: RunEvent[] = []
  await consumeEvents(response(1), (event) => events.push(event))
  await expect(consumeEvents(response(2), (event) => events.push(event))).rejects.toThrow()
  expect(events).toEqual([frame, end])
})

test('delivers activity before the response finishes and rejects a truncated stream', async () => {
  let controller!: ReadableStreamDefaultController<Uint8Array>
  const response = new Response(
    new ReadableStream<Uint8Array>({
      start(c) {
        controller = c
      },
    }),
    {
      headers: { 'content-type': 'text/event-stream' },
    },
  )
  const frame = (seq: number, kind: string) =>
    new TextEncoder().encode(
      'data: ' +
        JSON.stringify({
          version: 1,
          seq,
          kind,
          run_id: 'active',
          at: 'now',
          payload: {},
        }) +
        '\n\n',
    )
  const events: RunEvent[] = []
  let received!: () => void
  const activity = new Promise<void>((resolve) => {
    received = resolve
  })
  const consuming = consumeEvents(response, (event) => {
    events.push(event)
    if (event.kind === 'tool.started') received()
  })
  controller.enqueue(frame(1, 'run.started'))
  controller.enqueue(frame(2, 'tool.started'))
  await activity
  expect(project('active', events).status).toBe('running')
  controller.close()
  await expect(consuming).rejects.toThrow('Koneksi terputus')
})
