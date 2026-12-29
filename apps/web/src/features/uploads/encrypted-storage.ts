import 'server-only'
import type { UTApi } from 'uploadthing/server'
import { RouteError } from '@/lib/api/route-error'
import { NO_STORE_HEADERS } from '@/lib/api/http'
import { MAX_UPLOAD_BYTES } from './components/upload-policy'

function storageKey() {
  const raw = process.env.UPLOAD_ENCRYPTION_KEY?.trim() ?? ''
  if (!/^[a-f0-9]{64}$/i.test(raw))
    throw new RouteError(503, 'UPLOAD_UNAVAILABLE', 'Storage key unavailable')
  return crypto.subtle.importKey('raw', Buffer.from(raw, 'hex'), 'AES-GCM', false, [
    'encrypt',
    'decrypt',
  ])
}
function options(
  iv: Uint8Array<ArrayBuffer>,
  purpose: 'file' | 'ticket',
  tenant: string,
  user: string,
) {
  return {
    name: 'AES-GCM',
    iv,
    additionalData: new TextEncoder().encode(JSON.stringify(['oxii-v1', purpose, tenant, user])),
  }
}
export async function encryptedUpload(api: UTApi, file: File, tenant: string, user: string) {
  const key = await storageKey()
  const iv = crypto.getRandomValues(new Uint8Array(12))
  const ciphertext = await crypto.subtle.encrypt(
    options(iv, 'file', tenant, user),
    key,
    await file.arrayBuffer(),
  )
  const blob = new File([iv, ciphertext], crypto.randomUUID() + '.bin', {
    type: 'application/octet-stream',
  })
  const { data } = await api.uploadFiles(blob, {
    contentDisposition: 'attachment',
    signal: AbortSignal.timeout(30000),
  })
  if (!data?.key) throw new Error()
  const url = new URL(data.ufsUrl)
  if (
    url.protocol !== 'https:' ||
    !url.hostname.endsWith('.ufs.sh') ||
    url.username ||
    url.password ||
    url.port
  )
    throw new Error()
  const payload = JSON.stringify({
    url: url.href,
    iv: Buffer.from(iv).toString('hex'),
    name: file.name,
    size: file.size,
    expires: Date.now() + 600000,
  })
  const nonce = crypto.getRandomValues(new Uint8Array(12))
  const sealed = await crypto.subtle.encrypt(
    options(nonce, 'ticket', tenant, user),
    key,
    new TextEncoder().encode(payload),
  )
  const ticket = Buffer.concat([nonce, new Uint8Array(sealed)]).toString('base64url')
  return { key: data.key, name: file.name, size: file.size, url: '/bff/uploads?ticket=' + ticket }
}

export async function downloadUpload(request: Request, tenant: string, user: string) {
  const key = await storageKey()
  let payload: { url: string; iv: string; name: string; size: number; expires: number }
  try {
    const ticket = new URL(request.url).searchParams.get('ticket')
    if (!ticket || ticket.length > 8192) throw new Error()
    const bytes = Buffer.from(ticket, 'base64url')
    const plain = await crypto.subtle.decrypt(
      options(bytes.subarray(0, 12), 'ticket', tenant, user),
      key,
      bytes.subarray(12),
    )
    payload = JSON.parse(new TextDecoder().decode(plain))
    if (payload.expires <= Date.now() || payload.size > MAX_UPLOAD_BYTES) throw new Error()
  } catch {
    throw new RouteError(403, 'INVALID_DOWNLOAD', 'Tautan tidak valid atau kedaluwarsa.')
  }
  try {
    const response = await fetch(payload.url, {
      redirect: 'error',
      cache: 'no-store',
      signal: AbortSignal.timeout(20000),
    })
    if (!response.ok) throw new Error()
    const bytes = await response.arrayBuffer()
    if (
      bytes.byteLength !== payload.size + 28 ||
      Buffer.from(bytes, 0, 12).toString('hex') !== payload.iv
    )
      throw new Error()
    const file = await crypto.subtle.decrypt(
      options(Buffer.from(payload.iv, 'hex'), 'file', tenant, user),
      key,
      bytes.slice(12),
    )
    return new Response(file, {
      headers: {
        ...NO_STORE_HEADERS,
        'Content-Type': 'application/octet-stream',
        'X-Content-Type-Options': 'nosniff',
        'Content-Disposition':
          "attachment; filename*=UTF-8''" +
          encodeURIComponent(payload.name).replace(
            /['()*]/g,
            (c) => '%' + c.charCodeAt(0).toString(16),
          ),
      },
    })
  } catch {
    throw new RouteError(502, 'DOWNLOAD_FAILED', 'Berkas tidak dapat diunduh.')
  }
}
