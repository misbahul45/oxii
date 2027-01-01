const STATUS_LABELS: Record<string, string> = {
  draft: 'Draf',
  active: 'Aktif',
  superseded: 'Digantikan',
  paused: 'Dijeda',
}

const EVENT_LABELS: Record<string, string> = {
  'automation_policy.draft_saved.v1': 'Draf kebijakan disimpan',
  'automation_policy.active.v1': 'Batas kebijakan diaktifkan',
  'automation.policy_activated.v1': 'Revisi kebijakan diaktifkan',
}

const ROLE_LABELS: Record<string, string> = {
  owner: 'Pemilik bisnis',
  user: 'Pemilik bisnis',
  USER: 'Pemilik bisnis',
}

export function formatPolicyStatus(status: string): string {
  const normalized = status.trim().toLowerCase()
  if (Object.hasOwn(STATUS_LABELS, normalized)) {
    return STATUS_LABELS[normalized] ?? 'Status tidak diketahui'
  }
  return 'Status tidak diketahui'
}

export function formatPolicyEvent(eventName: string): string {
  const normalized = eventName.trim()
  if (Object.hasOwn(EVENT_LABELS, normalized)) {
    return EVENT_LABELS[normalized] ?? 'Perubahan kebijakan tercatat'
  }
  return 'Perubahan kebijakan tercatat'
}

export function formatActorRole(role: string): string {
  const normalized = role.trim()
  if (Object.hasOwn(ROLE_LABELS, normalized)) {
    return ROLE_LABELS[normalized] ?? 'Pengguna'
  }
  return 'Pengguna'
}

export function formatMoney(amount: number | string, currency: string): string {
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

export function formatPolicyTimestamp(iso: string | null): string {
  if (!iso) return 'Belum tersedia'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return 'Waktu tidak valid'
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function formatPolicyErrorMessage(code: string | undefined, status?: number): string {
  if (status === 401 || code === 'UNAUTHENTICATED' || code === 'UNAUTHORIZED') {
    return 'Sesi Anda telah berakhir. Silakan masuk kembali.'
  }
  if (status === 403 || code === 'FORBIDDEN' || code === 'CSRF_REJECTED') {
    return 'Anda tidak memiliki izin untuk mengubah kebijakan otomatisasi bisnis ini.'
  }
  if (code === 'IDEMPOTENCY_CONFLICT') {
    return 'Permintaan dengan kunci yang sama memiliki isi berbeda. Muat ulang halaman lalu coba lagi.'
  }
  if (status === 409 || code === 'VERSION_CONFLICT') {
    return 'Kebijakan telah diperbarui oleh permintaan lain. Muat ulang data lalu coba lagi.'
  }
  if (status === 404 || code === 'NOT_FOUND') {
    return 'Kebijakan atau revisi yang diminta tidak ditemukan.'
  }
  if (status === 422 || status === 400 || code === 'VALIDATION_ERROR') {
    return 'Nilai batas atau revisi tidak valid. Periksa kembali masukan Anda.'
  }
  return 'Terjadi kendala saat memproses kebijakan otomatisasi. Silakan coba lagi.'
}
