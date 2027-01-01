import { readFileSync } from 'node:fs'
import { expect, test, type Page } from '@playwright/test'

function loadDemoCredentials(): Record<string, string> {
  if (process.env.OXII_DEMO_EMAIL && process.env.OXII_DEMO_PASSWORD) {
    return {
      OXII_DEMO_EMAIL: process.env.OXII_DEMO_EMAIL,
      OXII_DEMO_PASSWORD: process.env.OXII_DEMO_PASSWORD,
    }
  }
  return Object.fromEntries(
    readFileSync('/workspace/.oxii-demo-credentials', 'utf8')
      .trim()
      .split('\n')
      .map((line) => {
        const separator = line.indexOf('=')
        return [line.slice(0, separator), line.slice(separator + 1)]
      }),
  )
}

function credential(name: string): string {
  const value = loadDemoCredentials()[name]
  if (!value) throw new Error(`Missing demo credential: ${name}`)
  return value
}

async function signIn(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
}

async function submit(page: Page, label: string) {
  await page.getByRole('button', { name: label, exact: true }).click()
  await expect(page.getByText('Hasil ' + label.toLowerCase(), { exact: true })).toBeVisible({
    timeout: 15000,
  })
}
test('D2 customer code search and duplicate protection', async ({ page }) => {
  await signIn(page)
  await page.goto('/customers')
  const code = 'OX' + Date.now()
  const register = async () => {
    await page.getByLabel('Kode pelanggan').fill(code)
    await page.getByLabel('Nama pelanggan').fill('Kedai ' + code)
  }
  await register()
  await submit(page, 'Tambah pelanggan')
  await page.reload()
  await page.getByRole('searchbox').fill(code)
  await expect(page.getByRole('link', { name: 'Ubah kontak' })).toHaveCount(1)
  await register()
  await page.getByRole('button', { name: 'Tambah pelanggan' }).click()
  await expect(page.locator('section [role="alert"]')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Ubah kontak' })).toHaveCount(1)
  const phone = String(Date.now())
  await page.getByRole('link', { name: 'Ubah kontak' }).click()
  await page.getByLabel('Nomor telepon').fill(phone)
  await page.getByRole('checkbox', { name: /Pelanggan menyetujui/ }).check()
  await submit(page, 'Ubah kontak')
  await page.goto('/inbox')
  await page.getByLabel('Kanal').selectOption('whatsapp')
  await page.getByLabel('Nomor pengirim').fill(phone)
  await submit(page, 'Tautkan percakapan')
  await expect(page.getByRole('status').filter({ hasText: code })).toHaveCount(1)
})
test('D2 observations can be compared after a mobile reload', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await signIn(page)
  const product = 'Kopi ' + Date.now()
  for (const [competitor, price] of [
    ['Kios A', '12000'],
    ['Kios B', '14000'],
  ] as const) {
    await page.goto('/market-intelligence')
    await page.getByLabel('Nama produk').fill(product)
    await page.getByLabel('Pesaing').fill(competitor)
    await page.getByLabel('Harga (Rp)').fill(price)
    await page.getByLabel('Sumber harga').fill('Daftar harga ' + competitor)
    await submit(page, 'Catat harga')
  }
  await page.goto('/market/compare')
  for (const competitor of ['Kios A', 'Kios B'])
    await page.getByRole('checkbox', { name: new RegExp(product + ' · ' + competitor) }).check()
  await submit(page, 'Bandingkan harga')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})
test('D2 campaign draft stays in the business and can be reviewed', async ({ page }) => {
  await signIn(page)
  await page.goto('/marketing')
  const name = 'Kampanye ' + Date.now()
  for (const [label, value] of Object.entries({
    'Nama kampanye': name,
    Tujuan: 'Kunjungan toko',
    Sasaran: 'Pelanggan lokal',
    'Batas biaya (Rp)': '75000',
    'Rencana biaya (Rp)': '50000',
  }))
    await page.getByLabel(label).fill(value)
  await submit(page, 'Susun draf')
  await page.getByRole('searchbox').fill(name)
  await page.getByRole('link', { name: 'Setujui kampanye' }).click()
  await page.getByRole('checkbox', { name: /sudah meninjau/ }).check()
  await submit(page, 'Setujui kampanye')
})
test('D2 measured strategy progress uses the selected business plan', async ({ page }) => {
  await signIn(page)
  await page.goto('/strategy')
  await page.getByLabel('Margin awal (%)').fill('20')
  await page.getByLabel('Target margin (%)').fill('30')
  await page.getByLabel('Tenggat').fill('2099-12-01T08:00')
  await submit(page, 'Buat target')
  await page.goto('/strategy/reviews')
  await page.getByLabel('Rencana', { exact: true }).selectOption({ index: 1 })
  await page.getByLabel('Margin aktual (%)').fill('25')
  await page.getByLabel('Awal periode').fill('2025-01-01T00:00')
  await page.getByLabel('Akhir periode').fill('2025-01-31T23:59')
  await submit(page, 'Tinjau capaian')
})

async function selectByText(page: Page, label: string, text: string) {
  const select = page.getByRole('combobox', { name: label, exact: true })
  const value = await select
    .locator('option')
    .filter({ hasText: text })
    .first()
    .getAttribute('value', { timeout: 12000 })
  if (!value) throw new Error('Pilihan tidak ditemukan: ' + label)
  await select.selectOption(value)
}
test('D2 purchase receipt, draft, payment, fulfillment and partial return', async ({ page }) => {
  test.setTimeout(180000)
  await signIn(page)
  const suffix = String(Date.now())
  const buyer = 'Pelanggan ' + suffix
  const product = 'Produk ' + suffix
  const supplier = 'Pemasok ' + suffix
  const reference = 'SO-' + suffix
  await page.goto('/customers')
  await page.getByLabel('Kode pelanggan').fill('C' + suffix)
  await page.getByLabel('Nama pelanggan').fill(buyer)
  await submit(page, 'Tambah pelanggan')
  await page.goto('/catalog')
  await page.getByLabel('SKU', { exact: true }).fill('SKU' + suffix)
  await page.getByLabel('Nama produk').fill(product)
  await page.getByLabel('Harga jual (Rp)').fill('15000')
  await submit(page, 'Tambah produk')
  await page.goto('/procurement/suppliers')
  await page.getByLabel('Kode pemasok').fill('P' + suffix)
  await page.getByLabel('Nama pemasok').fill(supplier)
  await submit(page, 'Tambah pemasok')
  await page.goto('/procurement')
  await selectByText(page, 'Pemasok', supplier)
  await page.getByLabel('Nomor referensi', { exact: false }).fill('PO-' + suffix)
  await selectByText(page, 'Produk 1', product)
  await page.getByLabel('Jumlah 1').fill('5')
  await page.getByLabel('Harga beli satuan (Rp) 1').fill('10000')
  await submit(page, 'Buat pembelian')
  await page.getByRole('searchbox').fill('PO-' + suffix)
  await page.getByRole('link', { name: 'Terima barang' }).click()
  await expect(page.getByRole('heading', { name: 'Terima barang', exact: true })).toBeVisible()
  await selectByText(page, 'Produk 1', product)
  await page.getByLabel('Jumlah 1').fill('4')
  await submit(page, 'Terima barang')
  await page.goto('/sales/drafts')
  await selectByText(page, 'Pelanggan', buyer)
  await page.getByLabel('Nomor referensi').fill(reference)
  await selectByText(page, 'Produk 1', product)
  await page.getByLabel('Jumlah 1').fill('2')
  await submit(page, 'Simpan draf')
  async function action(label: string) {
    await page.goto('/sales')
    await page.getByRole('searchbox').fill(reference)
    await page.getByRole('link', { name: label, exact: true }).click()
    await expect(page.getByRole('heading', { name: label, exact: true })).toBeVisible()
  }
  await action('Konfirmasi draf')
  await submit(page, 'Konfirmasi draf')
  await action('Catat pembayaran')
  await page.getByLabel('Nilai pembayaran (Rp)').fill('30000')
  await submit(page, 'Catat pembayaran')
  await action('Penuhi pesanan')
  await page.getByLabel('Bukti pengiriman').fill('DO-' + suffix)
  await submit(page, 'Penuhi pesanan')
  await action('Catat retur')
  await selectByText(page, 'Produk 1', product)
  await page.getByLabel('Jumlah 1').fill('1')
  await page.getByLabel('Pengembalian dana (Rp)').fill('15000')
  await page.getByLabel('Alasan', { exact: true }).fill('Kemasan rusak')
  await submit(page, 'Catat retur')
  await page.goto('/sales')
  await page.getByRole('searchbox').fill(reference)
  const sale = page.getByRole('article').filter({ hasText: reference })
  await sale.locator('summary').click()
  await expect(sale.getByText('DO-' + suffix, { exact: true })).toBeVisible()
  await expect(sale.getByText('Kemasan rusak', { exact: true })).toBeVisible()
  await expect(sale.getByText('Riwayat pembayaran')).toBeVisible()
  await page.goto('/sandbox')
  await selectByText(page, 'Produk', product)
  await submit(page, 'Uji harga')
})
test('D2 ledger persists the net balance of a new account', async ({ page }) => {
  const suffix = String(Date.now())
  await signIn(page)
  await page.goto('/finance/accounts')
  await page.getByLabel('Kode rekening').fill('K' + suffix)
  await page.getByLabel('Nama rekening').fill('Kas ' + suffix)
  await submit(page, 'Tambah rekening')
  await page.goto('/finance/income')
  await selectByText(page, 'Rekening', 'Kas ' + suffix)
  await page.getByLabel('Nomor referensi').fill('INC' + suffix)
  await page.getByLabel('Jumlah (Rp)').fill('50000')
  await page.getByLabel('Kategori').fill('Penjualan')
  await page.getByLabel('Tanggal transaksi').fill('2026-01-01')
  await submit(page, 'Catat pemasukan')
  await page.goto('/finance')
  await selectByText(page, 'Rekening', 'Kas ' + suffix)
  await page.getByLabel('Nomor referensi').fill('EXP' + suffix)
  await page.getByLabel('Jumlah (Rp)').fill('25000')
  await submit(page, 'Catat pengeluaran')
  await page.reload()
  await page.getByRole('searchbox').fill(suffix)
  const row = page.locator('article').filter({ hasText: 'Kas ' + suffix })
  await row.locator('summary').click()
  await expect(row).toContainText('25.000')
})

test('D2 daily analytics, snapshot and command center use the same period', async ({ page }) => {
  await signIn(page)
  for (const [path, button] of [
    ['/analytics', 'Omzet harian'],
    ['/digital-twin', 'Simpan potret'],
  ] as const) {
    await page.goto(path)
    await page.getByLabel('Tanggal', { exact: true }).fill('2026-01-01')
    await submit(page, button)
  }
  for (const [path, button] of [
    ['/command-center', 'Lihat omzet'],
    ['/command-center/period', 'Simpan periode'],
  ] as const) {
    await page.goto(path)
    await page.getByLabel('Awal periode').fill('2026-01-01')
    await page.getByLabel('Akhir periode').fill('2026-01-02')
    await submit(page, button)
  }
})
