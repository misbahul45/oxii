import type {
  ImportJobState,
  ImportPreview,
  ImportRow,
  ImportRowState,
} from '../schemas/import-sync.schema'

export function formatImportState(state: ImportJobState): string {
  switch (state) {
    case 'uploaded':
      return 'Terunggah'
    case 'validated':
      return 'Tervalidasi'
    case 'confirmed':
      return 'Diterapkan sebagian'
    case 'failed':
      return 'Gagal'
  }
}

export function formatRowState(state: ImportRowState): string {
  switch (state) {
    case 'pending':
      return 'Menunggu'
    case 'valid':
      return 'Valid'
    case 'conflict':
      return 'Konflik'
    case 'applied':
      return 'Diterapkan'
    case 'failed':
      return 'Gagal'
  }
}

export function formatRowError(code: string): string {
  const labels: Record<string, string> = {
    missing_sku_column: 'Kolom SKU hilang',
    sku_missing: 'SKU kosong',
    name_missing: 'Nama kosong',
    price_invalid: 'Harga tidak valid',
    duplicate_sku_in_file: 'SKU duplikat di dalam berkas',
    sku_exists_in_catalog: 'SKU sudah ada di katalog',
  }
  return labels[code] ?? code
}

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function summarizeRows(rows: ImportRow[]): { valid: number; conflicts: number } {
  return rows.reduce(
    (acc, row) => {
      if (row.state === 'valid' || row.state === 'applied') acc.valid += 1
      else acc.conflicts += 1
      return acc
    },
    { valid: 0, conflicts: 0 },
  )
}

export function importReasonLabel(reason: string | null): string {
  if (reason === 'missing_sku_column') return 'Kolom SKU hilang pada berkas impor.'
  return reason ?? 'Impor belum dapat diterapkan.'
}

export function formatImportError(error: unknown): string {
  if (error instanceof Error) return error.message
  return 'Permintaan impor gagal. Coba lagi.'
}

export function previewSummary(preview: ImportPreview): string {
  const summary = preview.summary
  if (preview.status === 'confirmed') {
    return `${summary.applied ?? 0} baris diterapkan, ${summary.failed ?? 0} baris gagal tetap tersedia untuk diperbaiki.`
  }
  if (preview.status === 'validated') {
    return `${summary.valid ?? 0} baris valid, ${summary.conflicts ?? 0} konflik dipisahkan sebelum penerapan.`
  }
  return importReasonLabel(preview.reason)
}

export function parseCsv(text: string): { columns: string[]; rows: Record<string, string>[] } {
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0)
  if (lines.length === 0) return { columns: [], rows: [] }
  const columns = (lines[0] ?? '').split(',').map((column) => column.trim())
  const rows = lines.slice(1).map((line) => {
    const cells = line.split(',')
    const row: Record<string, string> = {}
    columns.forEach((column, index) => {
      row[column] = (cells[index] ?? '').trim()
    })
    return row
  })
  return { columns, rows }
}

export function defaultMapping(columns: string[]): Record<string, string> {
  const lowered = columns.map((column) => column.toLowerCase())
  const mapping: Record<string, string> = {}
  const skuIndex = lowered.findIndex((column) => column === 'sku' || column === 'kode')
  const nameIndex = lowered.findIndex((column) => column === 'name' || column === 'nama')
  const priceIndex = lowered.findIndex((column) => column === 'price' || column === 'harga')
  if (skuIndex >= 0) mapping.sku = columns[skuIndex] ?? ''
  if (nameIndex >= 0) mapping.name = columns[nameIndex] ?? ''
  if (priceIndex >= 0) mapping.price = columns[priceIndex] ?? ''
  return mapping
}
