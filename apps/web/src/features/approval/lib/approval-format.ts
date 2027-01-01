const STATUS_LABELS: Record<string, string> = {
  pending: 'Menunggu tinjauan',
  approved: 'Disetujui',
  rejected: 'Ditolak',
  revision_requested: 'Perlu revisi',
  canceled: 'Dibatalkan',
  expired: 'Kedaluwarsa',
}

const RISK_LABELS: Record<string, string> = {
  low: 'Risiko rendah',
  medium: 'Risiko sedang',
  high: 'Risiko tinggi',
  critical: 'Risiko kritis',
}

const OUTCOME_LABELS: Record<string, string> = {
  verified: 'Terverifikasi',
  approved_pending_execution: 'Menunggu eksekusi',
  recorded: 'Tercatat',
  revision_pending: 'Revisi diminta',
}

const EVIDENCE_LABELS: Record<string, string> = {
  margin_after: 'Margin setelah perubahan',
  margin_delta: 'Perubahan margin',
  expected_roas: 'Estimasi ROAS',
  risk_note: 'Catatan risiko',
  source: 'Sumber',
  sku: 'SKU',
  new_price: 'Harga baru',
  old_price: 'Harga lama',
  confidence: 'Tingkat keyakinan',
  reason: 'Alasan',
}

export function formatEvidenceLabel(key: string): string {
  const normalized = key.trim().toLowerCase()
  if (Object.hasOwn(EVIDENCE_LABELS, normalized)) {
    return EVIDENCE_LABELS[normalized] ?? 'Detail bukti'
  }
  const readable = key.trim().replaceAll('_', ' ').replaceAll('-', ' ').replace(/\s+/g, ' ')
  if (!readable) return 'Detail bukti'
  return readable.charAt(0).toUpperCase() + readable.slice(1)
}

export function formatEvidenceValue(value: unknown): string {
  if (value === null || value === undefined) return 'Tidak tersedia'
  if (typeof value === 'boolean') return value ? 'Ya' : 'Tidak'
  if (typeof value === 'string' || typeof value === 'number') return String(value)
  if (Array.isArray(value)) {
    return value.map((entry) => formatEvidenceValue(entry)).join(', ')
  }
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>)
    if (entries.length === 0) return 'Kosong'
    return entries
      .map(([k, v]) => `${formatEvidenceLabel(k)}: ${formatEvidenceValue(v)}`)
      .join('; ')
  }
  return String(value)
}

const MAX_APPROVAL_TTL_MS = 24 * 60 * 60 * 1000

export function isEffectiveExpired(createdAt: string, expiresAt: string, nowMs: number): boolean {
  if (nowMs <= 0) return false
  const createdMs = new Date(createdAt).getTime()
  const expiresMs = new Date(expiresAt).getTime()
  if (Number.isNaN(expiresMs)) return false
  const cappedMs = Number.isNaN(createdMs)
    ? expiresMs
    : Math.min(expiresMs, createdMs + MAX_APPROVAL_TTL_MS)
  return cappedMs <= nowMs
}

export function isReauthRequiredMessage(rawMessage: string | undefined): boolean {
  if (!rawMessage) return false
  return rawMessage.toLowerCase().includes('re-authentication')
}

export function formatApprovalStatus(status: string): string {
  const key = status.trim().toLowerCase()
  if (Object.hasOwn(STATUS_LABELS, key)) {
    return STATUS_LABELS[key] ?? 'Status tidak diketahui'
  }
  return 'Status tidak diketahui'
}

export function formatRiskLevel(risk: string): string {
  const key = risk.trim().toLowerCase()
  if (Object.hasOwn(RISK_LABELS, key)) {
    return RISK_LABELS[key] ?? 'Risiko tidak diketahui'
  }
  return 'Risiko tidak diketahui'
}

export function formatOutcomeLabel(outcome: string): string {
  const key = outcome.trim().toLowerCase()
  if (Object.hasOwn(OUTCOME_LABELS, key)) {
    return OUTCOME_LABELS[key] ?? 'Tercatat'
  }
  return 'Tercatat'
}

export function formatApprovalMoney(amount: number | string, currency: string): string {
  const numeric = typeof amount === 'string' ? Number(amount) : amount
  if (!Number.isFinite(numeric)) {
    return currency === 'USD' ? '$0' : 'Rp0'
  }
  const code = currency.trim().toUpperCase() === 'USD' ? 'USD' : 'IDR'
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: code,
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(numeric)
}

export function formatApprovalTimestamp(iso: string | null): string {
  if (!iso) return 'Belum tersedia'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return 'Waktu tidak valid'
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function shortHash(hash: string): string {
  if (hash.length <= 16) return hash
  return `${hash.slice(0, 8)}...${hash.slice(-8)}`
}

export function isHighRiskItem(
  riskLevel: string,
  reauthRequired: boolean,
  estimatedCostAmount: number | string = 0,
  currency = 'IDR',
): boolean {
  const key = riskLevel.trim().toLowerCase()
  if (reauthRequired || key === 'high' || key === 'critical') return true
  const cost =
    typeof estimatedCostAmount === 'string' ? Number(estimatedCostAmount) : estimatedCostAmount
  if (!Number.isFinite(cost)) return false
  return currency.trim().toUpperCase() === 'USD' ? cost >= 1000 : cost >= 10_000_000
}

export function formatApprovalError(
  code: string | undefined,
  status?: number,
  rawMessage?: string,
): string {
  if (status === 401 || code === 'UNAUTHENTICATED' || code === 'UNAUTHORIZED') {
    return 'Sesi Anda telah berakhir. Silakan masuk kembali.'
  }
  if (status === 403 && isReauthRequiredMessage(rawMessage)) {
    return 'Tindakan risiko tinggi membutuhkan verifikasi ulang sesi terbaru. Keluar dan masuk kembali untuk melanjutkan.'
  }
  if (status === 403 || code === 'FORBIDDEN' || code === 'CSRF_REJECTED') {
    return 'Tindakan ditolak. Pastikan Anda pemilik bisnis aktif untuk ruang usaha ini.'
  }
  if (code === 'IDEMPOTENCY_CONFLICT') {
    return 'Permintaan duplikat memiliki isi berbeda. Muat ulang halaman lalu coba lagi.'
  }
  if (status === 409 || code === 'VERSION_CONFLICT') {
    return 'Usulan berubah, sudah diputuskan, dibatalkan, atau kedaluwarsa. Muat ulang untuk meninjau versi terbaru.'
  }
  if (status === 422 || status === 400 || code === 'VALIDATION_ERROR') {
    return 'Masukan keputusan atau alasan revisi tidak valid.'
  }
  return 'Terjadi kendala saat memproses persetujuan. Silakan coba lagi.'
}
