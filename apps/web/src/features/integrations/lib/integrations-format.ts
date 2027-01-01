import type { IntegrationConnection, IntegrationState } from '../schemas/integrations.schema'

export function formatIntegrationState(state: IntegrationState): string {
  switch (state) {
    case 'connected':
      return 'Terhubung'
    case 'pending':
      return 'Tertunda'
    case 'disconnected':
      return 'Terputus'
  }
}

export function formatScopeLabel(scope: string): string {
  const [resource = '', action = ''] = scope.split(':')
  const resourceLabel: Record<string, string> = {
    catalog: 'Katalog',
    inventory: 'Stok',
  }
  const actionLabel: Record<string, string> = {
    read: 'baca',
    write: 'tulis',
  }
  return `${resourceLabel[resource] ?? resource} (${actionLabel[action] ?? action})`
}

export function formatConsentPurpose(purpose: string): string {
  const labels: Record<string, string> = {
    'catalog:read': 'Baca katalog',
    optional_analytics: 'Analitik opsional',
    optional_product_telemetry: 'Telemetri produk opsional',
    optional_marketing_insights: 'Wawasan pemasaran opsional',
    optional_ai_processing: 'Pemrosesan AI opsional',
    optional_ai_training: 'Pelatihan AI opsional',
  }
  return labels[purpose] ?? purpose
}

export function formatTimestamp(value: string | null): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function formatIntegrationError(error: unknown): string {
  if (error instanceof Error) {
    if (error.message.includes('write')) return 'Penyedia meminta izin tulis. Koneksi ditahan.'
    return error.message
  }
  return 'Permintaan integrasi gagal. Coba lagi.'
}

export function isWriteScopeDemand(connection: IntegrationConnection): boolean {
  return connection.pending_reason === 'provider_requests_write_scope'
}
