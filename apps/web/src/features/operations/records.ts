import { z } from 'zod'
import type { Operation } from './routes'
export const businessData = z.record(z.string(), z.json())
export type BusinessData = z.infer<typeof businessData>
export const collections: Record<Operation['group'], [string, ...string[]]> = {
  CMD: ['cards', 'orders'],
  STR: ['strategies', 'reviews'],
  MKT: ['observations'],
  CAM: ['campaigns'],
  CUS: ['customers'],
  INB: ['conversations'],
  PRD: ['products'],
  SAL: ['orders'],
  INV: ['stock', 'reservations', 'branches'],
  PUR: ['purchases', 'suppliers'],
  FIN: ['transactions', 'accounts'],
  ANA: ['metrics', 'orders'],
  TWN: ['snapshots'],
  SIM: ['scenarios', 'snapshots'],
  OUT: ['outcomes', 'feedback'],
}
const keys: Record<string, string> = {
  executions: 'execution_id',
  metrics: 'metric_id',
  scenarios: 'scenario_id',
  order_items: 'order_item_id',
  orders: 'order_id',
  purchases: 'order_id',
  products: 'product_id',
  reservations: 'reservation_id',
  customers: 'customer_id',
  campaigns: 'campaign_id',
  branches: 'branch_id',
  suppliers: 'supplier_id',
  accounts: 'account_id',
  strategies: 'strategy_id',
  observations: 'observation_id',
  snapshots: 'snapshot_id',
  outcomes: 'outcome_id',
  actions: 'action_id',
}
const targetCollections: Record<string, string> = {
  'PRD-002': 'products',
  'CUS-002': 'customers',
  'CAM-002': 'campaigns',
  'INV-002': 'reservations',
  'PUR-002': 'purchases',
}
export function collectionFor(row: Operation) {
  return targetCollections[row.id] ?? collections[row.group][0]
}
export function rowsOf(data: BusinessData, name: string): BusinessData[] {
  if (name === 'order_items') {
    const reserved = new Set(
      rowsOf(data, 'reservations')
        .filter((row) => row.status !== 'released')
        .map((row) => row.order_item_id),
    )
    return rowsOf(data, 'orders')
      .filter((order) => order.status === 'draft' || order.status === 'confirmed')
      .flatMap((order) =>
        rowsOf(order, 'items')
          .filter((item) => !reserved.has(item.id))
          .map((item) => ({ ...item, name: String(order.reference) + ' · ' + String(item.sku) })),
      )
  }
  const value = data[name]
  if (!Array.isArray(value)) return []
  const rows = value.filter(
    (row): row is BusinessData => row !== null && typeof row === 'object' && !Array.isArray(row),
  )
  if (name === 'customers')
    return rows.map((row) => {
      const contact = row.contact
      return {
        ...row,
        version:
          contact && typeof contact === 'object' && !Array.isArray(contact)
            ? (contact.version ?? 0)
            : (row.version ?? 0),
      }
    })
  return rows
}
export function recordId(row: BusinessData, collection: string) {
  return String(row.id ?? row[keys[collection] ?? 'id'] ?? '')
}
export function recordName(row: BusinessData) {
  if (row.reference) return String(row.reference)
  if (
    row.scenario_id &&
    row.assumptions &&
    typeof row.assumptions === 'object' &&
    !Array.isArray(row.assumptions)
  )
    return (
      'Harga +' +
      String(row.assumptions.price_change_percent) +
      '% · ' +
      String(row.scenario_id).slice(0, 8)
    )
  if (row.day) return 'Tanggal ' + String(row.day)
  if (row.price_change_percent !== undefined)
    return 'Perubahan ' + String(row.price_change_percent) + '%'
  if (row.completed_at) return 'Eksekusi ' + String(row.completed_at)
  if (row.competitor && row.product)
    return String(row.product) + ' · ' + String(row.competitor) + ' · ' + String(row.price)
  if (row.target_margin !== undefined)
    return (
      'Margin ' +
      String(row.baseline_margin) +
      '% → ' +
      String(row.target_margin) +
      '% · ' +
      String(row.deadline).slice(0, 10)
    )
  if (row.counterparty_number) return String(row.channel) + ' · ' + String(row.counterparty_number)
  for (const key of [
    'name',
    'title',
    'customer_name',
    'product_name',
    'sku',
    'code',
    'reference',
    'order_number',
    'date',
    'description',
    'reason',
    'label',
    'subject',
    'competitor',
    'period_start',
  ]) {
    const value = row[key]
    if (typeof value === 'string' && value) return value
  }
  return ''
}
const labels: Record<string, string> = {
  cards: 'Ringkasan',
  metrics: 'Metrik',
  feedback: 'Masukan',
  period_start: 'Awal periode',
  period_end: 'Akhir periode',
  reference: 'Referensi',
  order_count: 'Jumlah pesanan',
  contact: 'Kontak',
  phone: 'Telepon',
  email: 'Email',
  updated_at: 'Diperbarui',
  counterparty_number: 'Nomor pengirim',
  channel: 'Kanal',
  summary: 'Ringkasan',
  objective: 'Tujuan',
  target_audience: 'Sasaran',
  budget_cap: 'Batas biaya',
  cost: 'Biaya',
  remaining: 'Sisa batas',
  sent: 'Dikirim',
  competitor: 'Pesaing',
  product: 'Produk',
  observed_at: 'Waktu pengamatan',
  price_spread: 'Selisih harga',
  items: 'Rincian',
  target_margin: 'Target margin (%)',
  baseline_margin: 'Margin awal (%)',
  margin_delta: 'Selisih margin',
  deadline: 'Tenggat',
  observed_margin: 'Margin aktual (%)',
  progress: 'Kemajuan',
  effective_at: 'Tanggal transaksi',
  category: 'Kategori',
  payments: 'Riwayat pembayaran',
  returns: 'Riwayat retur',
  locations: 'Stok per lokasi',
  paid: 'Sudah dibayar',
  proof: 'Bukti pengiriman',
  carrier: 'Jasa pengiriman',
  refund_amount: 'Dana dikembalikan',
  paid_amount: 'Sudah dibayar',
  total_amount: 'Total',
  cut_off: 'Waktu potong',
  target: 'Target',
  value: 'Nilai',
  assumptions: 'Asumsi',
  baseline: 'Acuan',
  current: 'Pembanding',
  day: 'Tanggal',
  price_change_percent: 'Perubahan harga (%)',
  source_version: 'Versi sumber',
  change: 'Perubahan',
  metric: 'Metrik',
  contact_name: 'Nama kontak',
  received_quantity: 'Diterima',
  products: 'Produk',
  orders: 'Pesanan',
  stock: 'Saldo stok',
  branches: 'Lokasi',
  reservations: 'Cadangan',
  purchases: 'Pembelian',
  suppliers: 'Pemasok',
  transactions: 'Transaksi',
  accounts: 'Rekening',
  customers: 'Pelanggan',
  strategies: 'Strategi',
  campaigns: 'Kampanye',
  observations: 'Harga pasar',
  snapshots: 'Potret usaha',
  conversations: 'Percakapan',
  reviews: 'Tinjauan',
  outcomes: 'Hasil',
  actions: 'Tindakan',
  scenarios: 'Skenario',
  periods: 'Periode',
  amount: 'Nilai',
  total: 'Total',
  sku: 'SKU',
  status: 'Status',
  quantity: 'Jumlah',
  created_at: 'Dibuat',
  price: 'Harga',
  available: 'Tersedia',
  reserved: 'Dicadangkan',
  version: 'Versi',
  source: 'Sumber',
  name: 'Nama',
  code: 'Kode',
  revenue: 'Omzet',
  currency: 'Mata uang',
  balance: 'Saldo',
  date: 'Tanggal',
  start_date: 'Tanggal mulai',
  end_date: 'Tanggal akhir',
  unit_price: 'Harga satuan',
  on_hand: 'Stok fisik',
  reason: 'Alasan',
  timezone: 'Zona waktu',
  description: 'Keterangan',
}
export function label(key: string) {
  return labels[key] ?? key.replaceAll('_', ' ').replace(/^./, (letter) => letter.toUpperCase())
}
const statuses: Record<string, string> = {
  linked: 'Tertaut',
  updated: 'Diperbarui',
  planned: 'Direncanakan',
  saved: 'Tersimpan',
  simulated: 'Disimulasikan',
  compared: 'Dibandingkan',
  recorded: 'Dicatat',
  partial: 'Sebagian',
  received: 'Diterima',
  consumed: 'Digunakan',
  captured: 'Diterima',
  returned: 'Dikembalikan',
  refunded: 'Dikembalikan',
  active: 'Aktif',
  archived: 'Diarsipkan',
  confirmed: 'Dikonfirmasi',
  cancelled: 'Dibatalkan',
  draft: 'Draf',
  paid: 'Lunas',
  fulfilled: 'Dipenuhi',
  pending: 'Menunggu',
  released: 'Dilepas',
  approved: 'Disetujui',
  reserved: 'Dicadangkan',
  open: 'Terbuka',
  closed: 'Ditutup',
}
export function display(key: string, value: string | number | boolean) {
  if (typeof value === 'boolean') return value ? 'Ya' : 'Tidak'
  if (typeof value === 'number')
    return /(?:paid|price|revenue|balance|amount|cost|total|income|expense|refund|budget)$/.test(
      key,
    )
      ? new Intl.NumberFormat('id-ID', {
          style: 'currency',
          currency: 'IDR',
          maximumFractionDigits: 0,
        }).format(value)
      : value.toLocaleString('id-ID')
  if (key === 'status') return statuses[value.toLowerCase()] ?? value
  return value
}
