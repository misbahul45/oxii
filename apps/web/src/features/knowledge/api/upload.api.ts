import { z } from 'zod'

import { formatFileSize } from '@/features/uploads/components/upload-policy'

import { knowledgeWorkspaceSlugSchema } from '../schemas/knowledge.schema'

const UPLOAD_PATH = '/bff/knowledge/uploads'
const UPLOAD_TIMEOUT_MS = 60_000

export const MAX_KNOWLEDGE_UPLOAD_BYTES = 5 * 1024 * 1024
export const MAX_KNOWLEDGE_UPLOAD_LABEL = '5 MiB'
export const KNOWLEDGE_UPLOAD_ACCEPTED_LABEL = 'teks, Markdown, CSV, JSON, HTML, atau XML'
export const KNOWLEDGE_UPLOAD_ACCEPT =
  '.txt,.md,.markdown,.csv,.json,.html,.htm,.xml,text/plain,text/markdown,text/csv,application/json,text/html,application/xml,text/xml'

const BINARY_EXTENSIONS = new Set([
  'pdf',
  'doc',
  'docx',
  'odt',
  'xls',
  'xlsx',
  'ods',
  'ppt',
  'pptx',
  'png',
  'jpg',
  'jpeg',
  'gif',
  'webp',
  'heic',
  'zip',
  'gz',
  'tar',
  'rar',
  '7z',
  'rtf',
  'ps',
])

const BINARY_MIME_PREFIXES = ['image/', 'audio/', 'video/', 'font/']

const BINARY_MIMES = new Set([
  'application/pdf',
  'application/zip',
  'application/gzip',
  'application/msword',
  'application/rtf',
  'application/postscript',
  'application/x-sqlite3',
])

export const knowledgeUploadInputSchema = z.object({
  workspace_slug: knowledgeWorkspaceSlugSchema,
  document_id: z.uuid(),
  subject: z
    .string()
    .trim()
    .min(1, 'Subjek wajib diisi.')
    .max(150, 'Subjek maksimal 150 karakter.'),
  version: z.coerce.number().int().min(1, 'Versi minimal 1.'),
  idempotency_key: z.uuid('Kunci idempotensi tidak valid.'),
})

export const knowledgeUploadResultSchema = z.object({
  status: z.literal('published'),
  subject: z.string().min(1),
  document_id: z.uuid(),
  version_id: z.uuid(),
  version: z.number().int().min(1),
  chunk_count: z.number().int().min(1).optional(),
  source_digest: z
    .string()
    .regex(/^[0-9a-f]{64}$/)
    .optional(),
})

const envelopeSchema = z.object({ data: knowledgeUploadResultSchema })

export type KnowledgeUploadInput = {
  workspaceSlug: string
  documentId: string
  subject: string
  version: number
  file: File
  idempotencyKey: string
  onProgress?: (percent: number) => void
}

export type KnowledgeUploadResult = z.infer<typeof knowledgeUploadResultSchema>

export type KnowledgeFileReview = { ok: true } | { ok: false; message: string }

const UNSUPPORTED_MESSAGE = `Berkas ini tidak didukung. Gunakan ${KNOWLEDGE_UPLOAD_ACCEPTED_LABEL}.`

function extensionOf(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot > 0 ? name.slice(dot + 1).toLowerCase() : ''
}

function isBinary(file: File): boolean {
  if (BINARY_EXTENSIONS.has(extensionOf(file.name))) return true
  if (BINARY_MIMES.has(file.type)) return true
  return BINARY_MIME_PREFIXES.some((prefix) => file.type.startsWith(prefix))
}

export function reviewKnowledgeFile(file: File | null | undefined): KnowledgeFileReview {
  if (!file) return { ok: false, message: 'Pilih satu berkas sumber terlebih dahulu.' }
  if (file.size === 0)
    return { ok: false, message: 'Berkas kosong. Pilih berkas yang memiliki isi.' }
  if (file.size > MAX_KNOWLEDGE_UPLOAD_BYTES) {
    return {
      ok: false,
      message: `Ukuran berkas ${formatFileSize(file.size)} melebihi batas ${MAX_KNOWLEDGE_UPLOAD_LABEL}.`,
    }
  }
  if (isBinary(file)) return { ok: false, message: UNSUPPORTED_MESSAGE }
  return { ok: true }
}

export class UploadRejected extends Error {}

const STATUS_MESSAGES = new Map<number, string>([
  [401, 'Sesi Anda berakhir. Masuk kembali lalu unggah berkas lagi.'],
  [403, 'Anda tidak diizinkan menerbitkan berkas di ruang kerja ini.'],
  [409, 'Permintaan ini sudah dipakai untuk isi berbeda. Muat ulang halaman lalu coba lagi.'],
  [413, `Berkas terlalu besar. Maksimal ${MAX_KNOWLEDGE_UPLOAD_LABEL}.`],
  [422, `Isi berkas tidak dapat dibaca. Gunakan ${KNOWLEDGE_UPLOAD_ACCEPTED_LABEL}.`],
])

function rejectionMessage(status: number): string {
  const known = STATUS_MESSAGES.get(status)
  if (known) return known
  if (status >= 500) return 'Server gagal memproses berkas. Coba lagi sebentar.'
  return 'Berkas ditolak. Periksa berkas lalu coba lagi.'
}

function parseBody(text: string): unknown {
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

function uploadBody(
  input: KnowledgeUploadInput,
  parsed: z.infer<typeof knowledgeUploadInputSchema>,
) {
  const body = new FormData()
  body.append('workspace_slug', parsed.workspace_slug)
  body.append('document_id', parsed.document_id)
  body.append('subject', parsed.subject)
  body.append('version', String(parsed.version))
  body.append('file', input.file, input.file.name)
  return body
}

export function publishKnowledgeUpload(
  input: KnowledgeUploadInput,
): Promise<KnowledgeUploadResult> {
  const review = reviewKnowledgeFile(input.file)
  if (!review.ok) return Promise.reject(new Error(review.message))

  const parsed = knowledgeUploadInputSchema.safeParse({
    workspace_slug: input.workspaceSlug,
    document_id: input.documentId,
    subject: input.subject,
    version: input.version,
    idempotency_key: input.idempotencyKey,
  })
  if (!parsed.success) {
    return Promise.reject(
      new Error(parsed.error.issues[0]?.message ?? 'Isian unggahan tidak valid.'),
    )
  }

  return new Promise<KnowledgeUploadResult>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', UPLOAD_PATH)
    xhr.timeout = UPLOAD_TIMEOUT_MS
    xhr.setRequestHeader('Accept', 'application/json')
    xhr.setRequestHeader('Idempotency-Key', parsed.data.idempotency_key)
    xhr.upload.onprogress = (event) => {
      if (!event.lengthComputable || event.total <= 0) return
      input.onProgress?.(Math.min(100, Math.round((event.loaded / event.total) * 100)))
    }
    xhr.onload = () => {
      if (xhr.status < 200 || xhr.status >= 300) {
        const message = rejectionMessage(xhr.status)
        const temporary = xhr.status >= 500 || xhr.status === 408 || xhr.status === 429
        reject(temporary ? new Error(message) : new UploadRejected(message))
        return
      }
      const envelope = envelopeSchema.safeParse(parseBody(xhr.responseText))
      if (!envelope.success) {
        reject(new Error('Respons server tidak dikenali. Coba lagi sebentar.'))
        return
      }
      resolve(envelope.data.data)
    }
    xhr.onerror = () =>
      reject(new Error('Tidak dapat menghubungi server OXII. Periksa koneksi lalu coba lagi.'))
    xhr.ontimeout = () =>
      reject(new Error('Unggahan melebihi batas waktu. Periksa koneksi lalu coba lagi.'))
    xhr.send(uploadBody(input, parsed.data))
  })
}
