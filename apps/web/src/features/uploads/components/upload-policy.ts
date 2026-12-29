export const MAX_UPLOAD_BYTES = 4 * 1024 * 1024
export const MAX_UPLOAD_LABEL = '4 MiB'

export type UploadCheck = { ok: true } | { ok: false; message: string }

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function checkUpload(file: File | null | undefined): UploadCheck {
  if (!file) return { ok: false, message: 'Pilih satu berkas terlebih dahulu.' }
  if (file.size === 0) {
    return { ok: false, message: 'Berkas kosong. Pilih berkas yang memiliki isi.' }
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return {
      ok: false,
      message: `Ukuran berkas ${formatFileSize(file.size)} melebihi batas ${MAX_UPLOAD_LABEL}.`,
    }
  }
  return { ok: true }
}
