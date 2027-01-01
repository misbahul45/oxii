import { ConsentApiError } from '../api/settings-security.api'

export type LocalizedPurposeCopy = {
  label: string
  description: string
  consequence: string
}

const PURPOSE_COPY: Record<string, LocalizedPurposeCopy> = {
  optional_analytics: {
    label: 'Analitik opsional',
    description:
      'Analitik penggunaan ruang usaha secara agregat untuk menyempurnakan fitur laporan.',
    consequence:
      'Pengumpulan analitik opsional dihentikan segera sementara operasional utama tetap berjalan.',
  },
  optional_product_telemetry: {
    label: 'Telemetri produk',
    description: 'Data interaksi non-esensial yang digunakan untuk diagnostik kualitas produk.',
    consequence:
      'Perekaman telemetri opsional dihentikan segera tanpa memengaruhi catatan keamanan.',
  },
  optional_marketing_insights: {
    label: 'Wawasan pemasaran',
    description: 'Atribusi kampanye dan rekomendasi pemasaran opsional untuk penawaran bisnis.',
    consequence: 'Pembuatan profil dan rekomendasi pemasaran opsional dihentikan segera.',
  },
  optional_ai_processing: {
    label: 'Pemrosesan AI opsional',
    description:
      'Penyusunan draf, ringkasan, dan rekomendasi kontekstual berbasis AI secara opsional.',
    consequence:
      'Permintaan pemrosesan AI opsional berikutnya diblokir sampai izin diberikan kembali.',
  },
  optional_ai_training: {
    label: 'Peningkatan model AI opsional',
    description:
      'Penggunaan pola bisnis teranonimkan secara sukarela untuk meningkatkan alur kerja AI.',
    consequence: 'Data bisnis dikecualikan dari seluruh proses peningkatan model AI berikutnya.',
  },
}

const EVENT_LABELS: Record<string, string> = {
  'settings_security.revoked.v1': 'Pencabutan izin opsional',
  'privacy.ai_consent_revoked.v1': 'Pencabutan izin pemrosesan AI',
  'settings_security.granted.v1': 'Pemulihan izin opsional',
}

const ROLE_LABELS: Record<string, string> = {
  owner: 'Pemilik bisnis',
  user: 'Pemilik bisnis',
  USER: 'Pemilik bisnis',
  admin: 'Admin ruang usaha',
  ADMIN: 'Admin platform',
  member: 'Anggota baca-saja',
  staff: 'Anggota baca-saja',
  viewer: 'Anggota baca-saja',
}

const ERROR_COPY = {
  FORBIDDEN: {
    title: 'Akses ditolak',
    message: 'Hanya pemilik bisnis terverifikasi yang dapat mengelola izin pemrosesan ini.',
  },
  UNAUTHORIZED: {
    title: 'Sesi berakhir',
    message: 'Silakan masuk kembali untuk melanjutkan pengelolaan persetujuan data.',
  },
  UNAUTHENTICATED: {
    title: 'Sesi berakhir',
    message: 'Silakan masuk kembali untuk melanjutkan pengelolaan persetujuan data.',
  },
  VERSION_CONFLICT: {
    title: 'Status persetujuan berubah',
    message:
      'Data izin ini telah diperbarui oleh permintaan lain. Muat ulang status terbaru lalu coba lagi.',
  },
  IDEMPOTENCY_CONFLICT: {
    title: 'Permintaan duplikat berbeda',
    message:
      'Permintaan serupa sebelumnya dikirim dengan rincian berbeda. Muat ulang halaman lalu coba kembali.',
  },
  VALIDATION_ERROR: {
    title: 'Data tidak valid',
    message: 'Periksa kembali tujuan pemrosesan atau catatan yang Anda masukkan lalu coba lagi.',
  },
  RATE_LIMITED: {
    title: 'Terlalu banyak permintaan',
    message: 'Tunggu beberapa saat sebelum mengirimkan perubahan persetujuan berikutnya.',
  },
  CSRF_REJECTED: {
    title: 'Permintaan ditolak',
    message: 'Asal permintaan tidak diizinkan. Muat ulang halaman ini lalu coba kembali.',
  },
  INVALID_RESPONSE: {
    title: 'Respons tidak sesuai',
    message: 'Format data dari server tidak sesuai. Muat ulang halaman lalu coba lagi.',
  },
} satisfies Record<string, { title: string; message: string }>

export function formatPurposeCopy(
  purpose: string,
  fallback?: Partial<LocalizedPurposeCopy>,
): LocalizedPurposeCopy {
  const match = Object.hasOwn(PURPOSE_COPY, purpose) ? PURPOSE_COPY[purpose] : undefined
  if (match) return match
  return {
    label: fallback?.label?.trim() || 'Tujuan pemrosesan opsional',
    description:
      fallback?.description?.trim() || 'Pengaturan pemrosesan data opsional untuk bisnis Anda.',
    consequence:
      fallback?.consequence?.trim() ||
      'Perubahan berlaku segera pada permintaan pemrosesan opsional berikutnya.',
  }
}

export function formatEventLabel(eventName: string): string {
  return (
    (Object.hasOwn(EVENT_LABELS, eventName) ? EVENT_LABELS[eventName] : undefined) ??
    'Perubahan persetujuan data'
  )
}

export function formatActorRole(role: string | null | undefined): string {
  if (!role || !role.trim()) return 'Pengguna'
  const trimmed = role.trim()
  if (trimmed === 'ADMIN') return ROLE_LABELS.ADMIN ?? 'Admin platform'
  if (Object.hasOwn(ROLE_LABELS, trimmed)) return ROLE_LABELS[trimmed] ?? 'Anggota baca-saja'
  const lowered = trimmed.toLowerCase()
  if (Object.hasOwn(ROLE_LABELS, lowered)) return ROLE_LABELS[lowered] ?? 'Anggota baca-saja'
  return 'Anggota baca-saja'
}

export function formatConsentError(error: unknown): {
  title: string
  message: string
  isConflict: boolean
} {
  if (error instanceof ConsentApiError) {
    if (Object.hasOwn(ERROR_COPY, error.code)) {
      const mapped = ERROR_COPY[error.code as keyof typeof ERROR_COPY]
      if (mapped) {
        return {
          title: mapped.title,
          message: mapped.message,
          isConflict: error.status === 409,
        }
      }
    }
    if (error.status === 409) {
      return {
        title: ERROR_COPY.VERSION_CONFLICT.title,
        message: ERROR_COPY.VERSION_CONFLICT.message,
        isConflict: true,
      }
    }
    if (error.status === 403) {
      return {
        title: ERROR_COPY.FORBIDDEN.title,
        message: ERROR_COPY.FORBIDDEN.message,
        isConflict: false,
      }
    }
    if (error.status === 401) {
      return {
        title: ERROR_COPY.UNAUTHORIZED.title,
        message: ERROR_COPY.UNAUTHORIZED.message,
        isConflict: false,
      }
    }
  }
  return {
    title: 'Tindakan belum berhasil',
    message: 'Terjadi kendala saat memproses permintaan privasi. Silakan muat ulang dan coba lagi.',
    isConflict: false,
  }
}

export function formatConsentTimestamp(
  value: string | null,
  fallbackLabel = 'Bawaan aktif',
): string {
  if (!value) return fallbackLabel
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return fallbackLabel
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}
