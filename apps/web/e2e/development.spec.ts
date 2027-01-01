import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    document.addEventListener('submit', (event) => {
      const form = event.target
      if (form instanceof HTMLFormElement && form.querySelector('input[type=password]')) {
        event.preventDefault()
      }
    })
  })
})

const credentials = Object.fromEntries(
  readFileSync(resolve(__dirname, '../../../.oxii-demo-credentials'), 'utf8')
    .trim()
    .split('\n')
    .map((line) => {
      const separator = line.indexOf('=')
      return [line.slice(0, separator), line.slice(separator + 1)]
    }),
)

function credential(name: string): string {
  const value = credentials[name]
  if (!value) throw new Error(`Missing demo credential: ${name}`)
  return value
}

test('unauthenticated users are redirected to login', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login\?next=/)
  await page.goto('/billing')
  await expect(page).toHaveURL(/\/login\?next=%2Fbilling$/)
})

test('settings sends one private attachment after authentication', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
  await page.goto('/settings')
  const rejected = await page.evaluate(async () => {
    const body = new FormData()
    body.append('file', new File([], 'empty.txt'))
    const response = await fetch('/bff/uploads', { method: 'POST', body })
    return { status: response.status, code: (await response.json()).error.code }
  })
  expect(rejected).toEqual({ status: 400, code: 'INVALID_FILE' })
  const url = 'https://example.ufs.sh/f/test?signature=example'
  const uploads: string[] = []
  await page.route('**/bff/uploads', async (route) => {
    uploads.push(route.request().postDataBuffer()?.toString() ?? '')
    await route.fulfill({
      status: 201,
      json: { data: { key: 'test', name: 'nota.txt', size: 4, url }, request_id: 'request-123' },
    })
  })
  await page.getByLabel('Berkas', { exact: true }).setInputFiles({
    name: 'nota.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('nota'),
  })
  await page.getByRole('button', { name: /unggah berkas/i }).click()
  await expect(page.getByRole('link', { name: /unduh berkas/i })).toHaveAttribute('href', url)
  expect(uploads).toHaveLength(1)
  expect(uploads[0]).toContain('name="file"; filename="nota.txt"')
})

test('a demo user signs in and completes a job', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
  await expect(page.getByRole('heading', { name: 'Dashboard', level: 1 })).toHaveCSS(
    'font-family',
    /space.?grotesk/i,
  )
  await expect(page.getByText('Total Jobs', { exact: true })).toHaveCSS(
    'font-family',
    /geist(?![\s_-]*mono)/i,
  )
  const jobId = await page.evaluate(async () => {
    const response = await fetch('/bff/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': crypto.randomUUID() },
      body: JSON.stringify({ task: 'Analyze the local development workflow' }),
    })
    if (response.status !== 202) throw new Error('Job submission failed: ' + response.status)
    return (await response.json()).data.job_id as string
  })
  expect(jobId).toBeTruthy()
  await expect
    .poll(
      () =>
        page.evaluate(async (id) => {
          const response = await fetch('/bff/jobs/' + id)
          return (await response.json()).data.status
        }, jobId),
      { timeout: 30000 },
    )
    .toBe('completed')
  await page.goto('/dashboard')
  const cell = page.getByRole('table').getByRole('cell', { name: 'completed' }).first()
  await expect(cell).toHaveCSS('font-family', /geist(?![\s_-]*mono)/i)
  await page.setViewportSize({ width: 360, height: 800 })
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    )
    .toBe(0)
})

async function signInLab(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Email').fill('owner@pm-evidence.local')
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
}

async function publishEvidence(page: Page, unique = false) {
  const subject = 'retur-' + crypto.randomUUID().slice(0, 8)
  const content =
    'Pengembalian diterima dalam tujuh hari dengan nota asli.' + (unique ? ' ' + subject : '')
  await signInLab(page)
  await page.goto('/knowledge')
  await page.getByLabel('Subjek', { exact: true }).fill(subject)
  await page.getByLabel('Isi dokumen').fill(content)
  const published = page.waitForResponse((response) =>
    response.url().endsWith('/bff/knowledge/requests'),
  )
  await page.getByRole('button', { name: 'Terbitkan revisi', exact: true }).click()
  const publication = await published
  expect(publication.ok()).toBe(true)
  const versionId: string = (await publication.json()).data.version_id
  await expect(
    page.getByText(`Revisi v1 "${subject}" berhasil diterbitkan.`, { exact: true }),
  ).toBeVisible()
  await page.getByLabel('Kata kunci').fill(subject)
  await page.getByRole('button', { name: 'Cari', exact: true }).click()
  await expect(page.getByRole('row').filter({ hasText: subject })).toContainText(content)
  return { subject, content, versionId }
}

test('publishes and searches active knowledge', async ({ page }) => {
  const { subject, content } = await publishEvidence(page)
  const row = page.getByRole('row').filter({ hasText: subject })
  await row.getByRole('button', { name: 'Revisi', exact: true }).click()
  await expect(page.getByLabel('Isi dokumen')).toHaveValue(content)
  const revision = 'Retur diterima dalam lima hari dengan bukti pembelian.'
  await page.getByLabel('Isi dokumen').fill(revision)
  await page.getByRole('button', { name: 'Terbitkan revisi', exact: true }).click()
  await expect(row).toContainText(revision)
  await expect(row).toContainText('v2')
  await row.getByRole('button', { name: 'Riwayat' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByText('v2', { exact: true })).toBeVisible()
  await dialog.getByRole('button', { name: 'Arsipkan', exact: true }).first().click()
  await dialog.getByRole('button', { name: 'Ya, arsipkan' }).click()
  await expect(dialog.getByText('Diarsipkan', { exact: true })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(row).toContainText(content)
  await expect(row).not.toContainText(revision)
  await page.setViewportSize({ width: 390, height: 844 })
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    )
    .toBe(0)
})

test('D1 notification delivery, readback and category preferences', async ({ page }) => {
  test.setTimeout(90000)
  await publishEvidence(page, true)
  await page.getByRole('link', { name: 'Buka pemberitahuan' }).click()
  await expect(page.getByRole('heading', { name: 'Pemberitahuan', exact: true })).toBeVisible()
  const first = page.getByRole('button', { name: /Tandai dibaca.*Pengetahuan baru/ }).first()
  await expect(first).toBeVisible()
  const saved = page.waitForResponse(
    (response) =>
      response.url().endsWith('/bff/notifications') && response.request().method() === 'POST',
  )
  await first.click()
  expect((await saved).ok()).toBe(true)
  await expect(page.getByRole('link', { name: /Pengetahuan baru/ }).first()).toBeVisible()
  const toggle = page.getByRole('switch', { name: 'Sinyal usaha' })
  const original = await toggle.isChecked()
  await toggle.click()
  await expect(toggle).toBeChecked({ checked: !original })
  await page.reload()
  await expect(toggle).toBeChecked({ checked: !original })
  await toggle.click()
  await expect(toggle).toBeChecked({ checked: original })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    )
    .toBe(0)
})

test('publishes an uploaded text file with server-generated chunks', async ({ page }) => {
  await signInLab(page)
  await page.goto('/knowledge')
  const subject = 'panduan-' + crypto.randomUUID().slice(0, 8)
  await page.getByLabel('Berkas sumber').setInputFiles({
    name: 'panduan.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('Simpan bukti pembelian untuk proses retur.'),
  })
  const upload = page.locator('form').filter({ has: page.getByLabel('Berkas sumber') })
  await upload.getByLabel('Subjek', { exact: true }).fill(subject)
  await upload.getByRole('button', { name: 'Terbitkan berkas' }).click()
  await expect(page.getByText('Berkas diterbitkan', { exact: true })).toBeVisible()
  await expect(page.getByText(/1 segmen/)).toBeVisible()
})

test('Copilot cites the published return policy and abstains without evidence', async ({
  page,
}) => {
  const { subject, content } = await publishEvidence(page)
  await page.goto('/copilot')
  await page.getByLabel('Pertanyaan', { exact: true }).fill('Apa syarat ' + subject + '?')
  await page.getByRole('button', { name: 'Tanya Copilot', exact: true }).click()
  await expect(page.locator('article').last().locator('blockquote')).toContainText(content)
  await expect(page.getByRole('button', { name: 'Hentikan' })).toHaveCount(0, { timeout: 60000 })
  const positive = page
    .locator('article')
    .last()
    .getByRole('button', { name: 'Membantu', exact: true })
  const saved = page.waitForResponse(
    (response) =>
      response.url().endsWith('/bff/copilot/runs') && response.request().method() === 'PATCH',
  )
  await positive.click()
  expect((await saved).ok()).toBe(true)
  await page.reload()
  await expect(positive).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('article').last()).toContainText('Apa syarat ' + subject + '?')
  await page.getByRole('button', { name: 'Kanvas', exact: true }).click()
  const panel = page.getByRole('complementary', { name: 'Kanvas Copilot' })
  await expect(
    panel.locator('.react-flow__node').filter({ hasText: 'Periksa data usaha' }),
  ).toBeVisible()
  await expect(panel.locator('.react-flow__edge').first()).toBeAttached()
  const divider = page.getByRole('separator', { name: 'Lebar kanvas' })
  await divider.press('ArrowLeft')
  await expect(divider).toHaveAttribute('aria-valuenow', '55')
  await panel.getByRole('button', { name: 'Aktivitas' }).click()
  await expect(panel.getByRole('list')).toContainText('Data diperiksa')
  await panel.getByRole('button', { name: 'Tugas', exact: true }).click()
  await expect(panel.getByRole('region', { name: 'Tugas latar belakang' })).toBeVisible()
  await panel.getByRole('button', { name: 'Tutup kanvas' }).click()
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('article').last().locator('blockquote')).toBeVisible()
  const missing = 'kosong-' + crypto.randomUUID().slice(0, 8)
  await page.getByLabel('Pertanyaan', { exact: true }).fill('Apa syarat ' + missing + '?')
  await page.getByRole('button', { name: 'Tanya Copilot', exact: true }).click()
  await expect(page.locator('article').last()).toContainText(
    /belum cukup|tidak tersedia|tidak ada|belum ada|tidak ditemukan|belum memiliki/i,
    { timeout: 60000 },
  )
  await expect(page.locator('article').last().locator('blockquote')).toHaveCount(0)
  await page.locator('article').nth(-2).getByRole('button', { name: 'Lihat proses' }).click()
  await expect(panel.locator('.react-flow__node').filter({ hasText: subject })).toBeVisible()
  await panel.getByRole('button', { name: 'Hasil' }).click()
  await expect(panel).toContainText(/tujuh|7/i)
})

test('confirms evidence-backed memory and removes it after revocation', async ({ page }) => {
  const { content, versionId, subject } = await publishEvidence(page, true)
  await page.goto('/memory')
  await page.getByLabel('Cari standar').fill(subject)
  await page.getByRole('button', { name: 'Cari', exact: true }).click()
  await page.getByLabel('Sumber aktif').selectOption(versionId)
  await expect(page.getByLabel('Preferensi', { exact: true })).toHaveValue(content)
  await page.getByRole('button', { name: 'Konfirmasi preferensi', exact: true }).click()
  await expect(page.getByLabel('Sumber aktif', { exact: true })).toHaveValue('')
  await expect(page.getByText(content, { exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByText(content, { exact: true })).toBeVisible()
  await page
    .getByText(content, { exact: true })
    .locator('../..')
    .getByRole('button', { name: 'Cabut', exact: true })
    .click()
  await page.getByLabel('Koreksi').fill('Panduan lama tidak berlaku lagi.')
  await page.getByRole('button', { name: 'Ya, cabut', exact: true }).click()
  await expect(page.getByText(content, { exact: true })).toHaveCount(0)
  await page.reload()
  await expect(page.getByLabel('Sumber aktif', { exact: true })).toBeVisible()
  await expect(page.getByText(content, { exact: true })).toHaveCount(0)
})

const labProducts = [
  'e98f65c9-24b7-5f82-b8b4-1b8a5cde2b84',
  '9e4fd99b-c0e9-510d-93ac-0e8a169ffcff',
] as const

test('saves personalization and restores defaults after reload', async ({ page }) => {
  await signInLab(page)
  await page.goto('/personalization')
  const density = page.getByLabel('Kepadatan informasi')
  await density.selectOption('compact')
  await page.getByRole('button', { name: 'Simpan preferensi' }).click()
  await expect(page.getByText('Preferensi berhasil disimpan.')).toBeVisible()
  await page.reload()
  await expect(density).toHaveValue('compact')
  await page.getByRole('button', { name: 'Atur ulang', exact: true }).click()
  await page.getByRole('button', { name: 'Ya, atur ulang' }).click()
  await expect(page.getByText('Preferensi berhasil diatur ulang ke bawaan.')).toBeVisible()
  await page.reload()
  await expect(density).toHaveValue('comfortable')
})

test('proposes and cancels a price change without executing it', async ({ page }) => {
  await signInLab(page)
  await page.goto('/action-center')
  await page.getByLabel('ID produk').fill(labProducts[0])
  await page.getByLabel('Versi harga saat ini').fill('1')
  await page.getByLabel('Harga usulan').fill('15000')
  await page.getByLabel('Alasan', { exact: true }).fill('Tinjau promo lokal')
  await page.getByRole('button', { name: 'Buat usulan' }).click()
  await page.getByRole('button', { name: 'Batalkan usulan' }).click()
  await page.getByLabel('Alasan pembatalan').fill('Promo ditunda')
  await page.getByRole('button', { name: 'Ya, batalkan' }).click()
  await expect(page.getByText(/Usulan dibatalkan: Promo ditunda/)).toBeVisible()
})

test('resolves a product from two candidates with a published source', async ({ page }) => {
  const { versionId } = await publishEvidence(page)
  await page.goto('/knowledge-graph')
  await page.getByLabel('ID versi sumber').fill(versionId)
  await page.getByLabel('ID kandidat produk').fill(labProducts.join(', '))
  await page.getByLabel('ID produk terpilih').fill(labProducts[1])
  await page.getByRole('button', { name: 'Selesaikan entitas' }).click()
  await expect(page.getByText('Entitas terselesaikan')).toBeVisible()
})

test('workspace navigation follows the active page on desktop and mobile', async ({ page }) => {
  await signInLab(page)
  await page.goto('/workspace')
  const navigation = page.getByRole('navigation', { name: 'Navigasi utama' })
  await expect(navigation).toBeVisible()
  await expect(navigation).toHaveCSS('background-color', 'rgb(25, 26, 30)')
  await expect(navigation).toHaveCSS('width', '248px')
  const logo = navigation.getByRole('img', { name: 'OXII' })
  await expect(logo).toHaveAttribute('src', /(?:%2F|\/)logo\.png/)
  await expect(logo).toHaveJSProperty('complete', true)
  await expect(logo).not.toHaveJSProperty('naturalWidth', 0)
  await expect(navigation.getByRole('link', { name: 'Ruang usaha' })).toHaveAttribute(
    'aria-current',
    'page',
  )
  await navigation.getByRole('button', { name: 'Pustaka' }).click()
  await navigation.getByRole('link', { name: 'Pengetahuan', exact: true }).click()
  await expect(page).toHaveURL(/\/knowledge$/)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: 'Buka navigasi' }).click()
  await navigation.getByRole('button', { name: 'Pengaturan' }).click()
  await navigation.getByRole('link', { name: 'Ruang usaha' }).click()
  await expect(page).toHaveURL(/\/workspace$/)
  await expect(navigation).toBeHidden()
})

test('reviews revenue evidence and retains its acknowledgement on reload', async ({ page }) => {
  await signInLab(page)
  const review = async () => {
    await page.goto('/proactive-intelligence')
    await page.getByLabel('Awal baseline').fill('2026-01-01')
    await page.getByLabel('Akhir baseline').fill('2026-01-02')
    await page.getByLabel('Awal periode kini').fill('2026-01-02')
    await page.getByLabel('Akhir periode kini').fill('2026-01-03')
    const response = page.waitForResponse('**/bff/proactive-intelligence/requests')
    await page.getByRole('button', { name: 'Tinjau sinyal' }).click()
    expect((await response).status()).toBe(200)
    await expect(page.getByText('-10000', { exact: true })).toBeVisible()
  }
  await review()
  const record = page.getByText('Diakui: Bukti omzet diperiksa.')
  if (await page.getByText('reviewed', { exact: true }).isVisible()) {
    await page.getByRole('button', { name: 'Akui sinyal' }).click()
    await page.getByLabel('Alasan pengakuan').fill('Bukti omzet diperiksa')
    await page.getByRole('button', { name: 'Ya, akui' }).click()
    await expect(record).toBeVisible()
  }
  await review()
  await expect(record).toBeVisible()
  await expect(page.getByRole('button', { name: 'Akui sinyal' })).toHaveCount(0)
})
