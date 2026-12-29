import { z } from 'zod'

import { checkUpload } from './upload-policy'

const UPLOAD_PATH = '/bff/uploads'

const uploadResultSchema = z
  .object({
    key: z.string().min(1),
    name: z.string().min(1),
    size: z.number().int().nonnegative(),
    url: z.union([
      z.url({ protocol: /^https$/ }),
      z.string().regex(/^\/bff\/uploads\?ticket=[A-Za-z0-9_-]+$/),
    ]),
  })
  .strict()

const uploadEnvelopeSchema = z.object({
  data: uploadResultSchema,
  request_id: z.string().min(1),
})

const errorEnvelopeSchema = z.object({
  error: z.object({ code: z.string().min(1), message: z.string() }),
})

export type UploadResult = z.infer<typeof uploadResultSchema>

const CODE_MESSAGES = new Map<string, string>([
  ['UNAUTHENTICATED', 'Sesi Anda berakhir. Masuk kembali lalu unggah lagi.'],
  ['FORBIDDEN', 'Anda tidak diizinkan mengunggah dari sini. Muat ulang halaman lalu coba lagi.'],
  ['PAYLOAD_TOO_LARGE', 'Berkas terlalu besar. Maksimal 4 MiB.'],
  ['INVALID_MEDIA_TYPE', 'Berkas tidak dapat dikirim. Coba lagi.'],
  ['UPLOAD_UNAVAILABLE', 'Layanan unggah belum tersedia. Coba lagi nanti.'],
  ['UPLOAD_FAILED', 'Server gagal menyimpan berkas. Coba lagi sebentar.'],
])

const STATUS_MESSAGES = new Map<number, string>([
  [401, 'Sesi Anda berakhir. Masuk kembali lalu unggah lagi.'],
  [403, 'Anda tidak diizinkan mengunggah dari sini. Muat ulang halaman lalu coba lagi.'],
  [413, 'Berkas terlalu besar. Maksimal 4 MiB.'],
  [415, 'Jenis berkas tidak didukung.'],
  [429, 'Terlalu banyak unggahan. Tunggu sebentar lalu coba lagi.'],
])

function rejectionMessage(status: number, payload: unknown): string {
  const envelope = errorEnvelopeSchema.safeParse(payload)
  const code = envelope.success ? envelope.data.error.code : null
  const serverMessage = envelope.success ? envelope.data.error.message.trim() : ''

  const codeMessage = code ? CODE_MESSAGES.get(code) : undefined
  if (codeMessage) return codeMessage

  const statusMessage = STATUS_MESSAGES.get(status)
  if (statusMessage) return statusMessage

  if (status >= 500) return 'Server gagal memproses berkas. Coba lagi sebentar.'

  return serverMessage || 'Berkas ditolak. Periksa berkas lalu coba lagi.'
}

export async function uploadFile(file: File, signal?: AbortSignal): Promise<UploadResult> {
  const check = checkUpload(file)
  if (!check.ok) throw new Error(check.message)

  const body = new FormData()
  body.append('file', file)

  let response: Response
  try {
    response = await fetch(UPLOAD_PATH, {
      method: 'POST',
      headers: { Accept: 'application/json' },
      body,
      credentials: 'same-origin',
      cache: 'no-store',
      signal,
    })
  } catch {
    throw new Error('Tidak dapat menghubungi server OXII. Periksa koneksi lalu coba lagi.')
  }

  const text = await response.text().catch(() => '')
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (!response.ok) throw new Error(rejectionMessage(response.status, payload))

  const parsed = uploadEnvelopeSchema.safeParse(payload)
  if (!parsed.success) throw new Error('Respons server tidak dikenali. Coba lagi sebentar.')

  return parsed.data.data
}
