export type Field = {
  multiple?: boolean
  key: string
  title: string
  type?:
    | 'items'
    | 'text'
    | 'number'
    | 'date'
    | 'datetime-local'
    | 'checkbox'
    | 'textarea'
    | 'email'
    | 'url'
    | 'tel'
  collection?: string
  options?: string[]
  optional?: boolean
  min?: number
  max?: number
  maxLength?: number
  step?: number | 'any'
  initial?: string | number
  hint?: string
}
export const forms: Record<string, Field[]> = {
  'STR-001': [
    { key: 'baseline_margin', title: 'Margin awal (%)', type: 'number', step: 'any' },
    { key: 'target_margin', title: 'Target margin (%)', type: 'number', step: 'any' },
    { key: 'deadline', title: 'Tenggat', type: 'datetime-local' },
  ],
  'STR-002': [
    { key: 'strategy_id', title: 'Rencana', collection: 'strategies' },
    { key: 'expected_version', title: 'Versi rencana', type: 'number', step: 'any' },
    { key: 'observed_margin', title: 'Margin aktual (%)', type: 'number', step: 'any' },
    { key: 'period_start', title: 'Awal periode', type: 'datetime-local' },
    { key: 'period_end', title: 'Akhir periode', type: 'datetime-local' },
  ],
  'MKT-001': [
    { key: 'product', title: 'Nama produk' },
    { key: 'competitor', title: 'Pesaing' },
    { key: 'price', title: 'Harga (Rp)', type: 'number', step: 'any' },
    { key: 'source', title: 'Sumber harga' },
  ],
  'MKT-002': [
    {
      key: 'observation_ids',
      title: 'Pilih minimal dua harga',
      collection: 'observations',
      multiple: true,
    },
  ],
  'CAM-001': [
    { key: 'name', title: 'Nama kampanye' },
    { key: 'objective', title: 'Tujuan' },
    { key: 'target_audience', title: 'Sasaran' },
    { key: 'budget_cap', title: 'Batas biaya (Rp)', type: 'number', step: 'any' },
    { key: 'cost', title: 'Rencana biaya (Rp)', type: 'number', step: 'any' },
  ],
  'CAM-002': [
    { key: 'expected_version', title: 'Versi', type: 'number', step: 'any' },
    {
      key: 'content_reviewed',
      title: 'Saya sudah meninjau isi dan biaya kampanye',
      type: 'checkbox',
    },
  ],
  'INB-001': [
    { key: 'channel', title: 'Kanal', options: ['whatsapp', 'email', 'chat'] },
    { key: 'counterparty_number', title: 'Nomor pengirim', type: 'tel' },
    { key: 'customer_id', title: 'Pelanggan', collection: 'customers', optional: true },
    { key: 'summary', title: 'Ringkasan percakapan', type: 'textarea', optional: true },
  ],
  'CUS-001': [
    { key: 'code', title: 'Kode pelanggan' },
    { key: 'name', title: 'Nama pelanggan' },
  ],
  'CUS-002': [
    { key: 'expected_version', title: 'Versi', type: 'number', step: 'any' },
    { key: 'contact_name', title: 'Nama kontak', optional: true },
    { key: 'phone', title: 'Nomor telepon', type: 'tel', optional: true },
    { key: 'email', title: 'Email', type: 'email', optional: true },
    { key: 'consent', title: 'Pelanggan menyetujui perubahan kontak', type: 'checkbox' },
  ],
  'PRD-001': [
    { key: 'sku', title: 'SKU' },
    { key: 'name', title: 'Nama produk' },
    { key: 'price', title: 'Harga jual (Rp)', type: 'number', step: 'any', min: 0 },
  ],
  'PRD-002': [{ key: 'reason', title: 'Alasan', type: 'textarea', optional: true }],
  'SAL-001': [
    { key: 'customer_id', title: 'Pelanggan', collection: 'customers' },
    { key: 'reference', title: 'Nomor referensi' },
    { key: 'items', title: 'Daftar barang', type: 'items' },
  ],
  'SAL-002': [{ key: 'reason', title: 'Alasan pembatalan', type: 'textarea', optional: true }],
  'SAL-003': [
    { key: 'amount', title: 'Nilai pembayaran (Rp)', type: 'number', step: 'any', min: 1 },
    { key: 'currency', title: 'Mata uang', options: ['IDR'], initial: 'IDR' },
    { key: 'reference', title: 'Referensi pembayaran', optional: true },
  ],
  'SAL-004': [
    { key: 'items', title: 'Daftar barang', type: 'items' },
    { key: 'refund_amount', title: 'Pengembalian dana (Rp)', type: 'number', step: 'any' },
    { key: 'reason', title: 'Alasan', type: 'textarea' },
  ],
  'SAL-005': [
    { key: 'proof', title: 'Bukti pengiriman' },
    { key: 'carrier', title: 'Jasa pengiriman', optional: true },
  ],
  'INV-001': [
    { key: 'order_item_id', title: 'Barang pesanan', collection: 'order_items' },
    { key: 'quantity', title: 'Jumlah', type: 'number', step: 'any', min: 0.001 },
    {
      key: 'expected_available',
      title: 'Stok tersedia saat diperiksa',
      type: 'number',
      step: 'any',
    },
  ],
  'INV-002': [],
  'INV-003': [
    { key: 'product_id', title: 'Produk', collection: 'products' },
    { key: 'from_branch', title: 'Lokasi asal', collection: 'branches' },
    { key: 'to_branch', title: 'Lokasi tujuan', collection: 'branches' },
    { key: 'quantity', title: 'Jumlah', type: 'number', step: 'any', min: 0.001 },
  ],
  'INV-004': [
    { key: 'product_id', title: 'Produk', collection: 'products' },
    { key: 'expected_quantity', title: 'Saldo tercatat', type: 'number', step: 'any' },
    { key: 'physical_count', title: 'Jumlah fisik', type: 'number', step: 'any' },
    { key: 'approved', title: 'Hasil hitung fisik telah disetujui', type: 'checkbox' },
  ],
  'PUR-001': [
    { key: 'supplier_id', title: 'Pemasok', collection: 'suppliers' },
    { key: 'reference', title: 'Nomor referensi', optional: true },
    { key: 'items', title: 'Daftar barang', type: 'items' },
  ],
  'PUR-002': [{ key: 'items', title: 'Daftar barang', type: 'items' }],
  'SET-LOCATION': [
    { key: 'code', title: 'Kode lokasi' },
    { key: 'name', title: 'Nama lokasi' },
  ],
  'SET-SUPPLIER': [
    { key: 'code', title: 'Kode pemasok' },
    { key: 'name', title: 'Nama pemasok' },
  ],
  'CMD-001': [
    { key: 'period_start', title: 'Awal periode', type: 'date' },
    { key: 'period_end', title: 'Akhir periode', type: 'date' },
  ],
  'CMD-002': [
    { key: 'period_start', title: 'Awal periode', type: 'date' },
    { key: 'period_end', title: 'Akhir periode', type: 'date' },
  ],
  'FIN-001': [
    { key: 'account_id', title: 'Rekening', collection: 'accounts' },
    { key: 'reference', title: 'Nomor referensi' },
    { key: 'amount', title: 'Jumlah (Rp)', type: 'number', step: 'any', min: 1 },
  ],
  'FIN-002': [
    { key: 'account_id', title: 'Rekening', collection: 'accounts' },
    { key: 'reference', title: 'Nomor referensi' },
    { key: 'amount', title: 'Jumlah (Rp)', type: 'number', step: 'any', min: 1 },
    { key: 'category', title: 'Kategori' },
    { key: 'effective_at', title: 'Tanggal transaksi', type: 'date' },
  ],
  'ANA-001': [{ key: 'day', title: 'Tanggal', type: 'date' }],
  'ANA-002': [
    { key: 'baseline_start', title: 'Awal periode acuan', type: 'date' },
    { key: 'baseline_end', title: 'Akhir periode acuan', type: 'date' },
    { key: 'current_start', title: 'Awal periode pembanding', type: 'date' },
    { key: 'current_end', title: 'Akhir periode pembanding', type: 'date' },
  ],
  'TWN-001': [{ key: 'day', title: 'Tanggal', type: 'date' }],
  'TWN-002': [
    { key: 'baseline_id', title: 'Potret acuan', collection: 'snapshots' },
    { key: 'current_id', title: 'Potret pembanding', collection: 'snapshots' },
  ],
  'SIM-001': [
    { key: 'product_id', title: 'Produk', collection: 'products' },
    {
      key: 'price_change_percent',
      title: 'Perubahan harga (%)',
      type: 'number',
      step: 'any',
      initial: 10,
    },
  ],
  'SIM-002': [
    { key: 'scenario_ids', title: 'Skenario harga', collection: 'scenarios', multiple: true },
  ],
  'OUT-001': [
    { key: 'execution_id', title: 'Eksekusi selesai', collection: 'executions' },
    { key: 'metric_id', title: 'Metrik harian', collection: 'metrics' },
    { key: 'target', title: 'Target omzet (Rp)', type: 'number', step: 'any', min: 0 },
  ],
  'OUT-002': [
    { key: 'outcome_id', title: 'Hasil terukur', collection: 'outcomes' },
    { key: 'feedback', title: 'Masukan', type: 'textarea' },
  ],
  'SET-ACCOUNT': [
    { key: 'code', title: 'Kode rekening' },
    { key: 'name', title: 'Nama rekening' },
  ],
  'SET-DRAFT': [
    { key: 'customer_id', title: 'Pelanggan', collection: 'customers' },
    { key: 'reference', title: 'Nomor referensi' },
    { key: 'items', title: 'Daftar barang', type: 'items' },
  ],
  'SET-CONFIRM': [],
}
export function fieldsFor(operation: string) {
  return forms[operation] ?? []
}
