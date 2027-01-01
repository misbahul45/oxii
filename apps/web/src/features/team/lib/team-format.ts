import { BffError } from '@/lib/api/bff-client'

import type { TeamActivityItem, TeamPermission } from '../schemas/team.schema'

const ERROR_MESSAGES: Record<string, string> = {
  MEMBER_ALREADY_EXISTS: 'Email ini sudah terdaftar sebagai anggota aktif pada bisnis ini.',
  INVITATION_CONFLICT: 'Undangan tertunda untuk email ini sudah ada.',
  INVITATION_UNAVAILABLE: 'Undangan tidak valid, kedaluwarsa, atau sudah ditutup.',
  ACCOUNT_OWNERSHIP_CONFLICT: 'Kepemilikan bisnis tidak dapat diubah atau dihapus.',
  ACTIVE_WORK_UNASSIGNED: 'Anggota ini masih memiliki tugas aktif yang perlu dialihkan.',
  VERSION_CONFLICT: 'Data telah berubah. Muat ulang halaman lalu coba kembali.',
  FORBIDDEN: 'Akses ditolak. Hanya pemilik bisnis terverifikasi yang dapat melihat arsip ini.',
  EXECUTION_CONFLICT: 'Tindakan ini bertentangan dengan status data saat ini.',
  IDEMPOTENCY_CONFLICT:
    'Permintaan duplikat dengan rincian berbeda terdeteksi. Muat ulang lalu coba lagi.',
  VALIDATION_ERROR: 'Data yang dikirim tidak valid. Periksa kembali lalu coba lagi.',
  WORKSPACE_UNAVAILABLE:
    'Fitur kolaborasi tim telah dipensiunkan dalam mode bisnis tunggal. Kelola profil bisnis Anda di Bisnis Saya.',
  NOT_FOUND: 'Catatan yang diminta tidak ditemukan.',
  UNAUTHORIZED: 'Sesi Anda telah berakhir. Silakan masuk kembali.',
  UNAUTHENTICATED: 'Sesi Anda telah berakhir. Silakan masuk kembali.',
  NETWORK_ERROR: 'Tidak dapat terhubung ke server OXII. Periksa koneksi Anda lalu coba lagi.',
}

export const TEAM_ROLE_LABELS: Record<string, string> = {
  owner: 'Pemilik',
  admin: 'Admin',
  manager: 'Manajer',
  staff: 'Staf',
  approver: 'Penyetuju',
  viewer: 'Pengamat',
  user: 'Pemilik bisnis',
}

export const TEAM_MEMBER_STATUS_LABELS: Record<string, string> = {
  active: 'Aktif',
  revoked: 'Dicabut',
}

export const TEAM_INVITATION_STATUS_LABELS: Record<string, string> = {
  pending: 'Menunggu',
  accepted: 'Diterima',
  rejected: 'Ditolak',
  revoked: 'Dicabut',
  expired: 'Kedaluwarsa',
}

const RESOURCE_TYPE_LABELS: Record<string, string> = {
  team_invitation: 'Undangan tim',
  workspace_membership: 'Keanggotaan',
  team_member: 'Keanggotaan',
  team_permission: 'Izin peran',
  role_permission: 'Izin peran',
  workspace: 'Ruang usaha',
}

export const TEAM_PERMISSION_INFO: Record<TeamPermission, { label: string; description: string }> =
  {
    'team:use': {
      label: 'Akses area tim',
      description: 'Menandai peran dengan akses tata kelola tim.',
    },
    'team:invite': {
      label: 'Kelola undangan',
      description: 'Membuat undangan baru, memeriksa riwayat, dan mencabut undangan.',
    },
    'team:manage_members': {
      label: 'Hapus anggota',
      description: 'Mencabut akses anggota dan mengalihkan tugas aktif.',
    },
    'team:manage_roles': {
      label: 'Ubah peran anggota',
      description: 'Mengubah peran anggota tim non-istimewa.',
    },
    'team:manage_permissions': {
      label: 'Ubah pengaturan izin',
      description: 'Khusus untuk pemilik ruang usaha.',
    },
    'team:view_activity': {
      label: 'Lihat anggota dan aktivitas',
      description: 'Melihat daftar anggota dan log audit tata kelola.',
    },
    'workspace:use': {
      label: 'Akses ruang usaha',
      description: 'Masuk dan bekerja di dalam ruang usaha bisnis ini.',
    },
    'workspace:configure': {
      label: 'Konfigurasi ruang usaha',
      description: 'Memperbarui profil bisnis, zona waktu, mata uang, dan cabang.',
    },
    'jobs:read': {
      label: 'Lihat tugas',
      description: 'Membaca tugas alur kerja dan pembaruan status eksekusi.',
    },
    'jobs:write': {
      label: 'Jalankan dan ubah tugas',
      description: 'Membuat tugas dan menerima pengalihan pekerjaan aktif.',
    },
    'approvals:review': {
      label: 'Tinjau persetujuan',
      description: 'Memeriksa usulan tindakan yang menunggu peninjauan.',
    },
    'approvals:decide': {
      label: 'Setujui atau tolak tindakan',
      description: 'Mengambil keputusan akhir atas permintaan persetujuan.',
    },
    'policies:manage': {
      label: 'Kelola kebijakan otomatisasi',
      description: 'Membuat dan mengaktifkan ambang dan revisi kebijakan.',
    },
    'audit:read': {
      label: 'Baca catatan audit',
      description: 'Memeriksa riwayat kepatuhan dan tindakan ruang usaha.',
    },
  }

export function formatTeamError(error: unknown, fallback: string): string {
  if (error instanceof BffError && Object.hasOwn(ERROR_MESSAGES, error.code)) {
    return ERROR_MESSAGES[error.code] ?? fallback
  }
  return fallback
}

export function formatRoleLabel(role: string): string {
  const key = role.trim().toLowerCase()
  return (Object.hasOwn(TEAM_ROLE_LABELS, key) ? TEAM_ROLE_LABELS[key] : undefined) ?? 'Anggota'
}

export function formatMemberStatusLabel(status: string): string {
  const key = status.trim().toLowerCase()
  return (
    (Object.hasOwn(TEAM_MEMBER_STATUS_LABELS, key) ? TEAM_MEMBER_STATUS_LABELS[key] : undefined) ??
    'Tidak diketahui'
  )
}

export function formatInvitationStatusLabel(status: string): string {
  const key = status.trim().toLowerCase()
  return (
    (Object.hasOwn(TEAM_INVITATION_STATUS_LABELS, key)
      ? TEAM_INVITATION_STATUS_LABELS[key]
      : undefined) ?? 'Tidak diketahui'
  )
}

export function formatResourceTypeLabel(resourceType: string): string {
  const key = resourceType.trim().toLowerCase()
  return (
    (Object.hasOwn(RESOURCE_TYPE_LABELS, key) ? RESOURCE_TYPE_LABELS[key] : undefined) ??
    'Catatan tim'
  )
}

export function formatTeamTimestamp(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function readDetailString(details: Record<string, unknown> | null, key: string): string | null {
  const value = details?.[key]
  return typeof value === 'string' && value.trim().length > 0 ? value : null
}

function readDetailNumber(details: Record<string, unknown> | null, key: string): number | null {
  const value = details?.[key]
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

export function formatActivityLabel(action: string): string {
  switch (action) {
    case 'team.invited.v1':
      return 'Undangan dikirim'
    case 'team.invitation_revoked.v1':
      return 'Undangan dicabut'
    case 'team.invitation_accepted.v1':
      return 'Undangan diterima'
    case 'team.invitation_rejected.v1':
      return 'Undangan ditolak'
    case 'team.role_updated.v1':
    case 'team.member_role_updated.v1':
      return 'Peran anggota diperbarui'
    case 'team.permission_updated.v1':
      return 'Izin peran diperbarui'
    case 'team.member_removed.v1':
      return 'Anggota dihapus'
    default:
      return 'Aktivitas tim tercatat'
  }
}

export function formatActivitySummary(item: TeamActivityItem): string {
  const details = item.details ?? null
  const email = readDetailString(details, 'email')
  const role = readDetailString(details, 'role')
  const previousRole = readDetailString(details, 'previous_role')
  const permission = readDetailString(details, 'permission')
  const granted = details?.granted
  const reassignedCount = readDetailNumber(details, 'reassigned_jobs_count')
  const revokedSessions = readDetailNumber(details, 'revoked_sessions_count')

  switch (item.action) {
    case 'team.invited.v1':
      return email
        ? `Mengundang ${email} sebagai ${formatRoleLabel(role ?? 'staff')}.`
        : `Undangan dikirim untuk peran ${formatRoleLabel(role ?? 'staff')}.`
    case 'team.invitation_revoked.v1':
      return email
        ? `Mencabut undangan tertunda untuk ${email}.`
        : 'Undangan tertunda dicabut dari arsip tim.'
    case 'team.invitation_accepted.v1':
      return `Undangan diterima dengan peran ${formatRoleLabel(role ?? 'staff')}.`
    case 'team.invitation_rejected.v1':
      return email ? `Undangan untuk ${email} ditolak.` : 'Undangan kolaborasi ditolak.'
    case 'team.role_updated.v1':
    case 'team.member_role_updated.v1':
      return previousRole && role
        ? `Peran diubah dari ${formatRoleLabel(previousRole)} menjadi ${formatRoleLabel(role)}.`
        : `Peran anggota diperbarui menjadi ${formatRoleLabel(role ?? 'staff')}.`
    case 'team.permission_updated.v1':
      if (permission && typeof granted === 'boolean') {
        const permLabel = TEAM_PERMISSION_INFO[permission as TeamPermission]?.label ?? 'Izin akses'
        return `${granted ? 'Mengizinkan' : 'Menonaktifkan'} "${permLabel}" untuk peran ${formatRoleLabel(role ?? 'staff')}.`
      }
      return 'Pengaturan izin peran diperbarui.'
    case 'team.member_removed.v1': {
      const parts: string[] = ['Anggota dihapus dari ruang usaha']
      if (reassignedCount !== null && reassignedCount > 0) {
        parts.push(`${reassignedCount} tugas aktif dialihkan`)
      }
      if (revokedSessions !== null) {
        parts.push(`${revokedSessions} sesi dicabut`)
      }
      return `${parts.join(', ')}.`
    }
    default:
      return `${formatResourceTypeLabel(item.resource_type)} tercatat dalam arsip audit.`
  }
}
