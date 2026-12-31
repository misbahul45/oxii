import { eventSchema, type RunEvent } from './run'

export async function consumeEvents(response: Response, receive: (event: RunEvent) => void) {
  if (
    !response.ok ||
    !response.body ||
    !response.headers.get('content-type')?.includes('text/event-stream')
  ) {
    throw new Error('Aliran percakapan tidak tersedia.')
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  let seq = 0
  let ended = false
  try {
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += value
      const lines = buffer.split('\n')
      buffer = lines.pop() ?? ''
      for (const line of lines) {
        if (!line.startsWith('data:')) continue
        const event = eventSchema.parse(JSON.parse(line.slice(5)))
        if (ended || event.seq !== ++seq) throw new Error('Urutan aktivitas tidak valid.')
        ended = ['run.completed', 'run.cancelled', 'run.failed'].includes(event.kind)
        receive(event)
      }
      if (buffer.length > 262144) throw new Error('Ukuran peristiwa melebihi batas.')
    }
    if (!ended || buffer.trim()) throw new Error('Koneksi terputus.')
  } finally {
    await reader.cancel()
  }
}
