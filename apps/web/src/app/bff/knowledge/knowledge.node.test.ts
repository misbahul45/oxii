import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { session, backend } = vi.hoisted(() => ({
  session: vi.fn(),
  backend: vi.fn(),
}))

vi.mock('server-only', () => ({}))
vi.mock('@/lib/auth/session', () => ({ getSession: session }))
vi.mock('@/lib/env', () => ({
  getServerConfig: () => ({
    apiUrl: 'http://127.0.0.1:8000',
    internalApiSecret: 'internal-secret',
    sessionSecret: 'test-secret',
    sessionTtlSeconds: 3600,
    timeoutMs: 8000,
    isProductionLike: false,
    appEnv: 'test',
    appVersion: 'test',
  }),
}))
vi.mock('@/lib/api/backend', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api/backend')>()),
  backendFetch: backend,
}))

import { BackendError } from '@/lib/api/backend'

import { GET as listDocuments } from './documents/route'
import { POST as publishRequest } from './requests/route'
import { POST as uploadKnowledge } from './uploads/route'
import { GET as getVersion } from './versions/[versionId]/route'

const ORIGIN = 'http://localhost:3000'
const DOCUMENT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const VERSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'
const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'

function get(path: string) {
  return new Request(`${ORIGIN}${path}`, { method: 'GET', headers: { origin: ORIGIN } })
}

function post(path: string, body: unknown, key: string | null = IDEMPOTENCY_KEY) {
  const headers: Record<string, string> = {
    origin: ORIGIN,
    'content-type': 'application/json',
  }
  if (key) headers['idempotency-key'] = key
  return new Request(`${ORIGIN}${path}`, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  })
}

function versionContext(versionId: string) {
  return { params: Promise.resolve({ versionId }) }
}

const VALID_BODY = {
  workspace_slug: 'toko-maju',
  document_id: DOCUMENT_ID,
  subject: 'Panduan Retur',
  version: 4,
  content: 'Isi revisi baru',
}

const MAX_UPLOAD_BYTES = 5 * 1024 * 1024

function uploadFields() {
  return {
    workspace_slug: 'toko-maju',
    document_id: DOCUMENT_ID,
    subject: 'Panduan Retur',
    version: '4',
  }
}

function upstreamFetch(status: number, payload?: unknown) {
  const fetchMock = vi.fn(
    async (_input: RequestInfo | URL, _init?: RequestInit) =>
      new Response(payload === undefined ? null : JSON.stringify(payload), {
        status,
        headers: { 'content-type': 'application/json' },
      }),
  )
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

beforeEach(() => {
  session.mockResolvedValue({ sub: 'user', tenant_id: 'tenant', token: 'backend-token' })
  backend.mockResolvedValue({
    data: { items: [], limit: 50, offset: 0 },
    status: 200,
    requestId: 'req-12345678',
  })
})

afterEach(() => {
  vi.clearAllMocks()
  vi.unstubAllGlobals()
})

describe('GET /bff/knowledge/documents', () => {
  it('requires a session', async () => {
    session.mockResolvedValue(null)
    const response = await listDocuments(get('/bff/knowledge/documents?workspace_slug=toko-maju'))
    expect(response.status).toBe(401)
    expect(backend).not.toHaveBeenCalled()
  })

  it('rejects missing or invalid workspace slug', async () => {
    for (const path of [
      '/bff/knowledge/documents',
      '/bff/knowledge/documents?workspace_slug=Bad Slug',
      '/bff/knowledge/documents?workspace_slug=toko-maju&limit=99',
    ]) {
      const response = await listDocuments(get(path))
      expect(response.status).toBe(400)
      const payload = await response.json()
      expect(payload.error.code).toBe('INVALID_QUERY')
    }
    expect(backend).not.toHaveBeenCalled()
  })

  it('forwards the validated query to the backend with the session token', async () => {
    const response = await listDocuments(
      get('/bff/knowledge/documents?workspace_slug=toko-maju&q=retur&limit=10&offset=5'),
    )
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith(
      '/api/v1/knowledge/documents?workspace_slug=toko-maju&q=retur&limit=10&offset=5',
      expect.objectContaining({ backendToken: 'backend-token' }),
    )
    const payload = await response.json()
    expect(payload.data).toEqual({ items: [], limit: 50, offset: 0 })
    expect(payload.request_id).toBe('req-12345678')
  })

  it('applies backend defaults when only the slug is given', async () => {
    await listDocuments(get('/bff/knowledge/documents?workspace_slug=toko-maju'))
    expect(backend).toHaveBeenCalledWith(
      '/api/v1/knowledge/documents?workspace_slug=toko-maju&q=&limit=50&offset=0',
      expect.anything(),
    )
  })

  it('maps backend errors through the shared handler', async () => {
    backend.mockRejectedValue(
      new BackendError({
        status: 403,
        code: 'FORBIDDEN',
        message: 'Workspace or object access denied',
        requestId: 'req-12345678',
      }),
    )
    const response = await listDocuments(get('/bff/knowledge/documents?workspace_slug=toko-maju'))
    expect(response.status).toBe(403)
    const payload = await response.json()
    expect(payload.error.code).toBe('FORBIDDEN')
  })
})

describe('POST /bff/knowledge/requests', () => {
  it('requires a session', async () => {
    session.mockResolvedValue(null)
    const response = await publishRequest(post('/bff/knowledge/requests', VALID_BODY))
    expect(response.status).toBe(401)
    expect(backend).not.toHaveBeenCalled()
  })

  it('rejects cross-site requests without a matching origin', async () => {
    const request = new Request(`${ORIGIN}/bff/knowledge/requests`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'idempotency-key': IDEMPOTENCY_KEY },
      body: JSON.stringify(VALID_BODY),
    })
    const response = await publishRequest(request)
    expect(response.status).toBe(403)
    const payload = await response.json()
    expect(payload.error.code).toBe('CSRF_REJECTED')
    expect(backend).not.toHaveBeenCalled()
  })

  it('requires a UUID idempotency key', async () => {
    const response = await publishRequest(post('/bff/knowledge/requests', VALID_BODY, 'nope'))
    expect(response.status).toBe(400)
    const payload = await response.json()
    expect(payload.error.code).toBe('IDEMPOTENCY_KEY_REQUIRED')
    expect(backend).not.toHaveBeenCalled()
  })

  it('validates the body and rejects unknown fields', async () => {
    const response = await publishRequest(
      post('/bff/knowledge/requests', { ...VALID_BODY, content: '' }),
    )
    expect(response.status).toBe(400)
    const payload = await response.json()
    expect(payload.error.code).toBe('VALIDATION_ERROR')

    const extra = await publishRequest(
      post('/bff/knowledge/requests', { ...VALID_BODY, token: 'leak' }),
    )
    expect(extra.status).toBe(400)
    expect(backend).not.toHaveBeenCalled()
  })

  it('forwards the body and idempotency key to the backend', async () => {
    backend.mockResolvedValue({
      data: {
        status: 'published',
        subject: 'panduan retur',
        document_id: DOCUMENT_ID,
        version_id: VERSION_ID,
        version: 4,
      },
      status: 200,
      requestId: 'req-12345678',
    })
    const response = await publishRequest(post('/bff/knowledge/requests', VALID_BODY))
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith('/api/v1/knowledge/requests', {
      method: 'POST',
      body: VALID_BODY,
      backendToken: 'backend-token',
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
    })
    const payload = await response.json()
    expect(payload.data.status).toBe('published')
    expect(payload.data.version).toBe(4)
  })
})

describe('GET /bff/knowledge/versions/[versionId]', () => {
  it('requires a session', async () => {
    session.mockResolvedValue(null)
    const response = await getVersion(
      get(`/bff/knowledge/versions/${VERSION_ID}?workspace_slug=toko-maju`),
      versionContext(VERSION_ID),
    )
    expect(response.status).toBe(401)
    expect(backend).not.toHaveBeenCalled()
  })

  it('rejects malformed version ids', async () => {
    const response = await getVersion(
      get('/bff/knowledge/versions/not-a-uuid?workspace_slug=toko-maju'),
      versionContext('not-a-uuid'),
    )
    expect(response.status).toBe(400)
    const payload = await response.json()
    expect(payload.error.code).toBe('INVALID_VERSION_ID')
    expect(backend).not.toHaveBeenCalled()
  })

  it('requires the workspace slug query param', async () => {
    const response = await getVersion(
      get(`/bff/knowledge/versions/${VERSION_ID}`),
      versionContext(VERSION_ID),
    )
    expect(response.status).toBe(400)
    const payload = await response.json()
    expect(payload.error.code).toBe('INVALID_QUERY')
    expect(backend).not.toHaveBeenCalled()
  })

  it('forwards to the backend versions endpoint with the slug', async () => {
    backend.mockResolvedValue({
      data: {
        document_id: DOCUMENT_ID,
        version_id: VERSION_ID,
        subject: 'panduan retur',
        version: 4,
        published_at: '2026-01-02T03:04:05+00:00',
        digest: 'a'.repeat(64),
        content: 'Isi lengkap',
        archived_at: null,
      },
      status: 200,
      requestId: 'req-12345678',
    })
    const response = await getVersion(
      get(`/bff/knowledge/versions/${VERSION_ID}?workspace_slug=toko-maju`),
      versionContext(VERSION_ID),
    )
    expect(response.status).toBe(200)
    expect(backend).toHaveBeenCalledWith(
      `/api/v1/knowledge/versions/${VERSION_ID}?workspace_slug=toko-maju`,
      expect.objectContaining({ backendToken: 'backend-token' }),
    )
    const payload = await response.json()
    expect(payload.data.content).toBe('Isi lengkap')
  })
})

describe('POST /bff/knowledge/uploads', () => {
  beforeEach(async () => {
    const actual = await vi.importActual<typeof import('@/lib/api/backend')>('@/lib/api/backend')
    backend.mockImplementation(actual.backendFetch)
  })

  const UPLOAD_RESULT = {
    status: 'published',
    subject: 'panduan retur',
    document_id: DOCUMENT_ID,
    version_id: VERSION_ID,
    version: 4,
    chunk_count: 3,
    source_digest: 'a'.repeat(64),
  }

  function uploadRequest(
    overrides: {
      fields?: Record<string, string>
      file?: { name: string; type: string; content: Uint8Array<ArrayBuffer> } | null
      key?: string | null
      withOrigin?: boolean
    } = {},
  ) {
    const headers: Record<string, string> = {}
    if (overrides.withOrigin !== false) headers.origin = ORIGIN
    if (overrides.key !== null) headers['idempotency-key'] = overrides.key ?? IDEMPOTENCY_KEY
    const form = new FormData()
    for (const [key, value] of Object.entries(overrides.fields ?? uploadFields())) {
      form.set(key, value)
    }
    if (overrides.file !== null) {
      const file = overrides.file ?? {
        name: 'panduan-retur.md',
        type: 'text/markdown',
        content: new Uint8Array([35, 32, 74, 117, 100, 117, 108]),
      }
      form.set('file', new File([file.content], file.name, { type: file.type }))
    }
    return new Request(`${ORIGIN}/bff/knowledge/uploads`, {
      method: 'POST',
      headers,
      body: form,
    })
  }

  it('requires a session', async () => {
    session.mockResolvedValue(null)
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
    const response = await uploadKnowledge(uploadRequest())
    expect(response.status).toBe(401)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects cross-site requests without a matching origin', async () => {
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
    const response = await uploadKnowledge(uploadRequest({ withOrigin: false }))
    expect(response.status).toBe(403)
    const payload = await response.json()
    expect(payload.error.code).toBe('CSRF_REJECTED')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('requires a UUID idempotency key', async () => {
    for (const key of [null, 'nope']) {
      const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
      const response = await uploadKnowledge(uploadRequest({ key }))
      expect(response.status).toBe(400)
      const payload = await response.json()
      expect(payload.error.code).toBe('IDEMPOTENCY_KEY_REQUIRED')
      expect(fetchMock).not.toHaveBeenCalled()
    }
  })

  it('rejects invalid form fields without calling the backend', async () => {
    for (const fields of [
      { ...uploadFields(), workspace_slug: 'Bad Slug' },
      { ...uploadFields(), document_id: 'not-a-uuid' },
      { ...uploadFields(), subject: '' },
      { ...uploadFields(), version: '0' },
    ]) {
      const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
      const response = await uploadKnowledge(uploadRequest({ fields }))
      expect(response.status).toBe(400)
      const payload = await response.json()
      expect(payload.error.code).toBe('VALIDATION_ERROR')
      expect(fetchMock).not.toHaveBeenCalled()
    }
  })

  it('requires a non-empty file part', async () => {
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
    const response = await uploadKnowledge(uploadRequest({ file: null }))
    expect(response.status).toBe(400)
    const payload = await response.json()
    expect(payload.error.code).toBe('VALIDATION_ERROR')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects files larger than 5 MiB', async () => {
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
    const response = await uploadKnowledge(
      uploadRequest({
        file: {
          name: 'besar.md',
          type: 'text/markdown',
          content: new Uint8Array(MAX_UPLOAD_BYTES + 1),
        },
      }),
    )
    expect(response.status).toBe(413)
    const payload = await response.json()
    expect(payload.error.code).toBe('PAYLOAD_TOO_LARGE')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('forwards multipart fields, the file and the idempotency key to the backend', async () => {
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT, request_id: 'req-12345678' })
    const response = await uploadKnowledge(uploadRequest())
    expect(response.status).toBe(200)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0] ?? []
    expect(String(url)).toBe('http://127.0.0.1:8000/api/v1/knowledge/uploads')
    expect(init?.method).toBe('POST')
    const headers = new Headers(init?.headers)
    expect(headers.get('authorization')).toBe('Bearer backend-token')
    expect(headers.get('x-internal-api-secret')).toBe('internal-secret')
    expect(headers.get('idempotency-key')).toBe(IDEMPOTENCY_KEY)
    const request = new Request(String(url), init)
    expect(request.headers.get('content-type')).toMatch(/^multipart\/form-data; boundary=/)
    const body = await request.formData()
    expect(body.get('workspace_slug')).toBe('toko-maju')
    expect(body.get('document_id')).toBe(DOCUMENT_ID)
    expect(body.get('subject')).toBe('Panduan Retur')
    expect(body.get('version')).toBe('4')
    const file = body.get('file')
    expect(file).toBeInstanceOf(File)
    if (file instanceof File) expect(file.name).toBe('panduan-retur.md')
    const payload = await response.json()
    expect(payload.data.status).toBe('published')
    expect(payload.data.chunk_count).toBe(3)
    expect(payload.request_id).toBe('req-12345678')
  })

  it('limits streamed multipart fields even without Content-Length', async () => {
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
    const request = uploadRequest({
      fields: { ...uploadFields(), extra: 'x'.repeat(MAX_UPLOAD_BYTES + 65536) },
    })
    request.headers.delete('content-length')
    const response = await uploadKnowledge(request)
    expect(response.status).toBe(413)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects an incomplete multipart body without forwarding it', async () => {
    const fetchMock = upstreamFetch(200, { data: UPLOAD_RESULT })
    const request = uploadRequest()
    request.headers.set('content-type', 'multipart/form-data')
    expect((await uploadKnowledge(request)).status).toBe(400)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('maps backend rejection errors through the shared handler', async () => {
    upstreamFetch(413, {
      error: { code: 'PAYLOAD_TOO_LARGE', message: 'Knowledge document is too large' },
      request_id: 'req-12345678',
    })
    const response = await uploadKnowledge(uploadRequest())
    expect(response.status).toBe(413)
    const payload = await response.json()
    expect(payload.error.code).toBe('PAYLOAD_TOO_LARGE')
    expect(payload.request_id).toBe('req-12345678')
  })

  it('maps backend server errors to an upstream error', async () => {
    upstreamFetch(500, { error: { code: 'INTERNAL_ERROR', message: 'boom' } })
    const response = await uploadKnowledge(uploadRequest())
    expect(response.status).toBe(502)
    const payload = await response.json()
    expect(payload.error.code).toBe('UPSTREAM_ERROR')
  })
})
