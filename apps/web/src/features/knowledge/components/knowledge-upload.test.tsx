import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { KnowledgeUpload } from './knowledge-upload'

const WORKSPACE_SLUG = 'toko-maju'
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
const REQUEST_ID = 'req_01HY9Z6T7V'

type ProgressListener = ((event: ProgressEvent) => void) | null

class FakeXhr {
  static instances: FakeXhr[] = []

  static latest(): FakeXhr {
    const instance = FakeXhr.instances.at(-1)
    if (!instance) throw new Error('no upload request was sent')
    return instance
  }

  upload: { onprogress: ProgressListener } = { onprogress: null }
  onload: (() => void) | null = null
  onerror: (() => void) | null = null
  onabort: (() => void) | null = null
  ontimeout: (() => void) | null = null
  timeout = 0
  method = ''
  url = ''
  status = 0
  responseText = ''
  headers: Record<string, string> = {}
  body: FormData | null = null

  constructor() {
    FakeXhr.instances.push(this)
  }

  open(method: string, url: string): void {
    this.method = method
    this.url = url
  }

  setRequestHeader(name: string, value: string): void {
    this.headers[name] = value
  }

  send(body: FormData): void {
    this.body = body
  }

  abort(): void {}

  emitProgress(loaded: number, total: number): void {
    this.upload.onprogress?.({ lengthComputable: true, loaded, total } as ProgressEvent)
  }

  respond(status: number, payload: unknown): void {
    this.status = status
    this.responseText = JSON.stringify(payload)
    this.onload?.()
  }

  fail(): void {
    this.onerror?.()
  }
}

function reviewableFile(name = 'panduan-retur.txt', type = 'text/plain') {
  return new File([new Uint8Array(1024)], name, { type })
}

function publishedBody(overrides: Record<string, unknown> = {}) {
  return {
    data: {
      status: 'published',
      subject: 'panduan retur',
      document_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
      version_id: '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60',
      version: 1,
      chunk_count: 3,
      source_digest: 'a'.repeat(64),
      ...overrides,
    },
    request_id: REQUEST_ID,
  }
}

function rejectedBody(code: string, message: string) {
  return { error: { code, message }, request_id: REQUEST_ID }
}

function renderUpload(onPublished?: (subject: string) => void) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  render(
    <QueryClientProvider client={client}>
      <KnowledgeUpload workspaceSlug={WORKSPACE_SLUG} onPublished={onPublished} />
    </QueryClientProvider>,
  )
  return { client, invalidate }
}

function submitButton(name = /^terbitkan berkas$/i) {
  return screen.getByRole('button', { name }) as HTMLButtonElement
}

beforeEach(() => {
  FakeXhr.instances = []
  vi.stubGlobal('XMLHttpRequest', FakeXhr)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('KnowledgeUpload', () => {
  it('explains the accepted files in Indonesian and waits for a chosen file', () => {
    renderUpload()

    expect(screen.getByRole('heading', { name: 'Unggah berkas pengetahuan' })).toBeTruthy()
    expect(screen.getByText(/teks, markdown, csv, json, html, atau xml/i)).toBeTruthy()
    expect(screen.getByText(/maksimal 5 MiB/i)).toBeTruthy()
    expect(screen.getByLabelText('Berkas sumber')).toBeTruthy()
    expect(submitButton().disabled).toBe(true)
    expect(screen.queryByText('Tinjau berkas')).toBeNull()
  })

  it('reviews the chosen file as version 1 of a new document without sending it', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())

    expect(screen.getByText('Tinjau berkas')).toBeTruthy()
    expect(screen.getByText('panduan-retur.txt')).toBeTruthy()
    expect(screen.getByText('1.0 KB')).toBeTruthy()
    expect(screen.getByText('v1')).toBeTruthy()
    expect(screen.getByLabelText('Subjek')).toBeTruthy()
    expect(submitButton().disabled).toBe(false)
    expect(FakeXhr.instances).toHaveLength(0)
  })

  it('rejects a binary file while reviewing, before any request', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(
      screen.getByLabelText('Berkas sumber'),
      reviewableFile('panduan.pdf', 'application/pdf'),
    )

    expect((await screen.findByRole('alert')).textContent).toMatch(/tidak didukung/i)
    expect(screen.queryByText('Tinjau berkas')).toBeNull()
    expect(FakeXhr.instances).toHaveLength(0)
  })

  it('refuses to publish without a subject', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.click(submitButton())

    expect((await screen.findByRole('alert')).textContent).toMatch(/subjek wajib diisi/i)
    expect(FakeXhr.instances).toHaveLength(0)
  })

  it('publishes the reviewed file as multipart to the knowledge upload route', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const onPublished = vi.fn()
    const { invalidate } = renderUpload(onPublished)

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan Retur')
    await user.click(submitButton())

    const xhr = FakeXhr.latest()
    expect(xhr.method).toBe('POST')
    expect(xhr.url).toBe('/bff/knowledge/uploads')
    expect(xhr.headers.Accept).toBe('application/json')
    expect(xhr.headers['Idempotency-Key']).toMatch(UUID_PATTERN)
    const body = xhr.body as FormData
    expect(body.get('workspace_slug')).toBe(WORKSPACE_SLUG)
    expect(body.get('subject')).toBe('Panduan Retur')
    expect(body.get('version')).toBe('1')
    expect(String(body.get('document_id'))).toMatch(UUID_PATTERN)
    expect((body.get('file') as File).name).toBe('panduan-retur.txt')

    xhr.respond(200, publishedBody())

    expect(await screen.findByText('Berkas diterbitkan')).toBeTruthy()
    expect(screen.getByText(/panduan retur · v1/)).toBeTruthy()
    expect(screen.getByText(/3 segmen/i)).toBeTruthy()
    expect(onPublished).toHaveBeenCalledWith('panduan retur')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['knowledge', 'documents'] })
  })

  it('shows upload progress and refuses a second publication while in flight', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan Retur')
    await user.click(submitButton())

    const xhr = FakeXhr.latest()
    const pending = submitButton(/menerbitkan/i)
    expect(pending.disabled).toBe(true)
    await user.click(pending)
    expect(FakeXhr.instances).toHaveLength(1)

    xhr.emitProgress(512, 1024)
    await waitFor(() => expect(screen.getByRole('status').textContent).toMatch(/50%/))

    xhr.respond(200, publishedBody())
    expect(await screen.findByText('Berkas diterbitkan')).toBeTruthy()
  })

  it('requests a smaller file instead of repeating an oversized upload', async () => {
    const user = userEvent.setup()
    renderUpload()
    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan')
    await user.click(submitButton())
    FakeXhr.latest().respond(413, rejectedBody('PAYLOAD_TOO_LARGE', 'too large'))
    expect((await screen.findByRole('alert')).textContent).toMatch(/terlalu besar/i)
    expect(screen.queryByRole('button', { name: 'Coba lagi' })).toBeNull()
    expect(submitButton().disabled).toBe(true)
  })

  it('reports a temporary failure in Indonesian and retries with the same idempotency key', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan Retur')
    await user.click(submitButton())

    const first = FakeXhr.latest()
    first.respond(503, rejectedBody('UPSTREAM_UNAVAILABLE', 'unavailable'))

    expect((await screen.findByRole('alert')).textContent).toMatch(/server gagal/i)
    expect(submitButton(/coba lagi/i).disabled).toBe(false)

    await user.click(submitButton(/coba lagi/i))

    const retry = FakeXhr.latest()
    expect(retry).not.toBe(first)
    expect(retry.headers['Idempotency-Key']).toBe(first.headers['Idempotency-Key'])
    expect((retry.body as FormData).get('document_id')).toBe(
      (first.body as FormData).get('document_id'),
    )

    retry.respond(200, publishedBody())
    expect(await screen.findByText('Berkas diterbitkan')).toBeTruthy()
  })

  it('mints a new idempotency key once the edited subject changes the payload', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan Retur')
    await user.click(submitButton())

    const first = FakeXhr.latest()
    first.respond(409, rejectedBody('EXECUTION_CONFLICT', 'stale evidence'))
    expect((await screen.findByRole('alert')).textContent).toMatch(/sudah dipakai/i)
    expect(screen.queryByRole('button', { name: 'Coba lagi' })).toBeNull()
    expect(submitButton().disabled).toBe(true)

    await user.type(screen.getByLabelText('Subjek'), ' Baru')
    await user.click(submitButton())

    const second = FakeXhr.latest()
    expect(second).not.toBe(first)
    expect(second.headers['Idempotency-Key']).not.toBe(first.headers['Idempotency-Key'])
    expect((second.body as FormData).get('subject')).toBe('Panduan Retur Baru')
  })

  it('reports an unreachable server and keeps the review for another attempt', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan Retur')
    await user.click(submitButton())

    FakeXhr.latest().fail()

    expect((await screen.findByRole('alert')).textContent).toMatch(
      /tidak dapat menghubungi server/i,
    )
    expect(screen.getByLabelText('Subjek')).toBeTruthy()
  })

  it('reports an unrecognised server response instead of a false success', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderUpload()

    await user.upload(screen.getByLabelText('Berkas sumber'), reviewableFile())
    await user.type(screen.getByLabelText('Subjek'), 'Panduan Retur')
    await user.click(submitButton())

    FakeXhr.latest().respond(200, { request_id: REQUEST_ID })

    expect((await screen.findByRole('alert')).textContent).toMatch(/tidak dikenali/i)
    expect(screen.queryByText('Berkas diterbitkan')).toBeNull()
  })
})
