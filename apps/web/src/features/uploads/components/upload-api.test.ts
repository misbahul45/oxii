import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { uploadFile } from './upload-api'
import { MAX_UPLOAD_BYTES } from './upload-policy'

const URL_SIGNED = 'https://storage.oxii.local/uploads/nota.pdf?signature=abc123'
const REQUEST_ID = 'req_01HY9Z6T7V'

const fetchMock = vi.fn()

function fileOf(bytes: number, name = 'nota.pdf') {
  return new File([new Uint8Array(bytes)], name, { type: 'application/pdf' })
}

function jsonResponse(body: unknown, status = 201) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as unknown as Response
}

function okBody() {
  return {
    data: { key: 'uploads/nota.pdf', name: 'nota.pdf', size: 2048, url: URL_SIGNED },
    request_id: REQUEST_ID,
  }
}

beforeEach(() => {
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('uploadFile', () => {
  it('posts the chosen file as multipart to the same-origin BFF route', async () => {
    fetchMock.mockResolvedValue(jsonResponse(okBody()))
    const file = fileOf(2048)

    const result = await uploadFile(file)

    expect(result).toEqual({
      key: 'uploads/nota.pdf',
      name: 'nota.pdf',
      size: 2048,
      url: URL_SIGNED,
    })
    const [path, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(path).toBe('/bff/uploads')
    expect(init.method).toBe('POST')
    expect(init.credentials).toBe('same-origin')
    expect(init.headers).toEqual({ Accept: 'application/json' })
    const body = init.body as FormData
    expect(body).toBeInstanceOf(FormData)
    expect(body.get('file')).toBe(file)
  })

  it('rejects a file over the limit before it reaches the network', async () => {
    await expect(uploadFile(fileOf(MAX_UPLOAD_BYTES + 1))).rejects.toThrow(/melebihi batas/i)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('translates an oversized rejection from the server', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        { error: { code: 'PAYLOAD_TOO_LARGE', message: 'too large' }, request_id: REQUEST_ID },
        413,
      ),
    )

    await expect(uploadFile(fileOf(2048))).rejects.toThrow(/terlalu besar/i)
  })

  it('translates an expired session', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        { error: { code: 'UNAUTHORIZED', message: 'unauthorized' }, request_id: REQUEST_ID },
        401,
      ),
    )

    await expect(uploadFile(fileOf(2048))).rejects.toThrow(/sesi anda berakhir/i)
  })

  it('prefers a useful server message for a rejected file', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        {
          error: { code: 'INVALID_UPLOAD', message: 'Berkas tidak dapat dibaca.' },
          request_id: REQUEST_ID,
        },
        400,
      ),
    )

    await expect(uploadFile(fileOf(2048))).rejects.toThrow('Berkas tidak dapat dibaca.')
  })

  it('rejects a response whose download link is not temporary HTTPS', async () => {
    const body = okBody()
    fetchMock.mockResolvedValue(
      jsonResponse({ ...body, data: { ...body.data, url: 'http://storage.oxii.local/nota.pdf' } }),
    )

    await expect(uploadFile(fileOf(2048))).rejects.toThrow(/tidak dikenali/i)
  })

  it('rejects a response without the data envelope', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ request_id: REQUEST_ID }))

    await expect(uploadFile(fileOf(2048))).rejects.toThrow(/tidak dikenali/i)
  })

  it('reports an unreachable server', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))

    await expect(uploadFile(fileOf(2048))).rejects.toThrow(/tidak dapat menghubungi server/i)
  })

  it('reports a server failure', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse({ error: { code: 'INTERNAL', message: 'boom' }, request_id: REQUEST_ID }, 500),
    )

    await expect(uploadFile(fileOf(2048))).rejects.toThrow(/server gagal/i)
  })
})
