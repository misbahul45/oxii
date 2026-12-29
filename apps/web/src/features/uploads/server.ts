import 'server-only'
import { UTApi } from 'uploadthing/server'
import { encryptedUpload } from './encrypted-storage'
import { RouteError } from '@/lib/api/route-error'
import { MAX_UPLOAD_BYTES, MAX_UPLOAD_LABEL } from './components/upload-policy'

const envelopeLimit = MAX_UPLOAD_BYTES + 65536

function tooLarge() {
  return new RouteError(413, 'PAYLOAD_TOO_LARGE', `Ukuran maksimum berkas ${MAX_UPLOAD_LABEL}.`)
}

export async function readUpload(request: Request) {
  const type = request.headers.get('content-type') ?? ''
  if (!/^multipart\/form-data;/i.test(type) || !request.body)
    throw new RouteError(415, 'INVALID_MEDIA_TYPE', 'Gunakan multipart/form-data.')
  if (Number(request.headers.get('content-length')) > envelopeLimit) throw tooLarge()
  let bytes = 0
  const bounded = request.body.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, controller) {
        bytes += chunk.byteLength
        if (bytes > envelopeLimit) throw tooLarge()
        controller.enqueue(chunk)
      },
    }),
  )
  const form = await new Response(bounded, { headers: { 'content-type': type } })
    .formData()
    .catch(() => {
      if (bytes > envelopeLimit) throw tooLarge()
      throw new RouteError(400, 'INVALID_BODY', 'Formulir tidak valid.')
    })
  const file = form.get('file')
  if (
    !file ||
    typeof file === 'string' ||
    !file.size ||
    !file.name.trim() ||
    Array.from(form.keys()).length !== 1
  )
    throw new RouteError(400, 'INVALID_FILE', 'Pilih satu berkas yang tidak kosong.')
  if (file.size > MAX_UPLOAD_BYTES) throw tooLarge()
  return file
}

export async function storeUpload(file: File, tenant: string, user: string) {
  const token = process.env.UPLOADTHING_TOKEN?.trim()
  if (!token) throw new RouteError(503, 'UPLOAD_UNAVAILABLE', 'Layanan unggah belum tersedia.')
  try {
    const api = new UTApi({ token, logLevel: 'None' })
    if (process.env.UPLOAD_ENCRYPTION_KEY) return await encryptedUpload(api, file, tenant, user)
    const result = await api.uploadFiles(
      Object.assign(file, { customId: [tenant, user, crypto.randomUUID()].join(':') }),
      { acl: 'private', contentDisposition: 'attachment', signal: AbortSignal.timeout(30000) },
    )
    if (!result.data?.key) throw new Error()
    const key = result.data.key
    const { ufsUrl } = await api.generateSignedURL(key, { expiresIn: 600 })
    if (new URL(ufsUrl).protocol !== 'https:') throw new Error()
    return { key, name: file.name, size: file.size, url: ufsUrl }
  } catch {
    throw new RouteError(502, 'UPLOAD_FAILED', 'Tidak dapat menyelesaikan unggahan.')
  }
}
