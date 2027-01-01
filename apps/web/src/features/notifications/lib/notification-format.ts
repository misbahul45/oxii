const CATEGORY_LABELS: Record<string, string> = {
  approval_requests: 'Permintaan persetujuan',
  policy_changes: 'Perubahan kebijakan',
  security_alerts: 'Peringatan keamanan',
  system_updates: 'Pembaruan sistem',
}

const CHANNEL_LABELS: Record<string, string> = {
  in_app: 'Dalam aplikasi',
  email: 'Email',
}

const PRIORITY_LABELS: Record<string, string> = {
  low: 'Rendah',
  normal: 'Normal',
  high: 'Tinggi',
  critical: 'Kritis',
}

const STATUS_LABELS: Record<string, string> = {
  unread: 'Belum dibaca',
  read: 'Sudah dibaca',
}

export function formatCategoryLabel(category: string): string {
  const key = category.trim().toLowerCase()
  if (Object.hasOwn(CATEGORY_LABELS, key)) {
    return CATEGORY_LABELS[key] ?? 'Kategori lainnya'
  }
  return 'Kategori lainnya'
}

export function formatChannelLabel(channel: string): string {
  const key = channel.trim().toLowerCase()
  if (Object.hasOwn(CHANNEL_LABELS, key)) {
    return CHANNEL_LABELS[key] ?? 'Kanal lainnya'
  }
  return 'Kanal lainnya'
}

export function formatPriorityLabel(priority: string): string {
  const key = priority.trim().toLowerCase()
  if (Object.hasOwn(PRIORITY_LABELS, key)) {
    return PRIORITY_LABELS[key] ?? 'Normal'
  }
  return 'Normal'
}

export function formatNotificationStatus(status: string): string {
  const key = status.trim().toLowerCase()
  if (Object.hasOwn(STATUS_LABELS, key)) {
    return STATUS_LABELS[key] ?? 'Status tidak diketahui'
  }
  return 'Status tidak diketahui'
}

export function formatNotificationTimestamp(iso: string | null): string {
  if (!iso) return 'Belum tersedia'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return 'Waktu tidak valid'
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function sanitizeActionUrl(url: string | null | undefined): string | null {
  if (!url) return null
  if (/[\u0000-\u001f\u007f]/.test(url)) return null
  const cleaned = url.trim()
  if (!cleaned || !cleaned.startsWith('/')) return null
  if (cleaned.startsWith('//')) return null
  if (cleaned.includes('://') || cleaned.includes('\\')) return null
  return cleaned
}

export function formatNotificationError(code: string | undefined, status?: number): string {
  if (status === 401 || code === 'UNAUTHENTICATED' || code === 'UNAUTHORIZED') {
    return 'Sesi Anda telah berakhir. Silakan masuk kembali.'
  }
  if (status === 403 || code === 'FORBIDDEN' || code === 'CSRF_REJECTED') {
    return 'Notifikasi tidak tersedia atau Anda tidak memiliki akses.'
  }
  if (code === 'IDEMPOTENCY_CONFLICT') {
    return 'Permintaan duplikat memiliki isi berbeda. Silakan muat ulang halaman.'
  }
  if (status === 409 || code === 'VERSION_CONFLICT') {
    return 'Data notifikasi telah diperbarui. Muat ulang halaman lalu coba lagi.'
  }
  if (status === 422 || status === 400 || code === 'VALIDATION_ERROR') {
    return 'Kategori atau kanal notifikasi yang dipilih tidak tersedia.'
  }
  return 'Terjadi kendala saat memproses notifikasi. Silakan coba lagi.'
}
