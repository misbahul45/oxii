import { randomUUID } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { expect, test, type Page } from '@playwright/test'

const credentials = Object.fromEntries(
  readFileSync('/workspace/.oxii-demo-credentials', 'utf8')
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

async function openLibrary(page: Page, slug: string) {
  await page.goto('/login')
  await page.getByLabel('Email').fill(`editor@${slug}.local`)
  await page.getByRole('textbox', { name: 'Sandi' }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
  await page.getByRole('link', { name: 'Pengetahuan', exact: true }).click()
  await expect(page).toHaveURL(/\/knowledge$/)
  await expect(page.getByRole('heading', { name: 'Pengetahuan', exact: true })).toBeVisible()
}

test('editor publication is searchable, cited, and can be revised', async ({ page }) => {
  test.setTimeout(90000)
  const slug = process.env.OXII_KNOWLEDGE_SLUG
  if (!slug) throw new Error('Local knowledge workspace slug required')
  const marker = randomUUID().slice(0, 8)
  const subject = `retur e2e ${marker}`
  const firstContent = `Panduan ${marker} memerlukan nomor pesanan.`
  const revisedContent = `Panduan ${marker} memerlukan nomor pesanan dan nota.`

  await openLibrary(page, slug)
  await page.getByLabel('Subjek').fill(subject)
  await page.getByLabel('Isi dokumen').fill(firstContent)
  await page.getByRole('button', { name: 'Terbitkan revisi' }).click()
  await expect(page.getByText(/berhasil diterbitkan/i)).toBeVisible({ timeout: 15000 })

  await page.getByLabel('Kata kunci').fill(marker)
  await expect(page.getByText(firstContent)).toBeVisible()
  const row = page.getByRole('row').filter({ hasText: subject })
  await row.getByRole('button', { name: 'Sumber' }).click()
  await expect(page.getByRole('dialog')).toContainText(firstContent)
  await expect(page.getByRole('dialog')).toContainText('v1')
  await page.keyboard.press('Escape')

  await row.getByRole('button', { name: 'Revisi' }).click()
  await expect(page.getByLabel('Versi')).toHaveValue('2')
  await page.getByLabel('Isi dokumen').fill(revisedContent)
  await page.getByRole('button', { name: 'Terbitkan revisi' }).click()
  await expect(page.getByText(/revisi v2.*berhasil diterbitkan/i)).toBeVisible({ timeout: 15000 })
  await expect(page.getByText(revisedContent)).toBeVisible()
  await expect(page.getByText(firstContent)).toHaveCount(0)
  await row.getByRole('button', { name: 'Sumber' }).click()
  await expect(page.getByRole('dialog')).toContainText(revisedContent)
  await expect(page.getByRole('dialog')).toContainText('v2')
  await page.keyboard.press('Escape')
  await row.getByRole('button', { name: 'Riwayat' }).click()
  const history = page.getByRole('dialog')
  await expect(history.getByText('v2', { exact: true })).toBeVisible()
  await expect(history.getByText('Aktif', { exact: true })).toHaveCount(1)
  await expect(history.getByText('v1', { exact: true })).toBeVisible()
  await page.keyboard.press('Escape')
})

test('editor reviews a file before publishing and reading its source', async ({ page }) => {
  test.setTimeout(90000)
  const slug = process.env.OXII_KNOWLEDGE_SLUG
  if (!slug) throw new Error('Local knowledge workspace slug required')
  const marker = randomUUID().slice(0, 8)
  await openLibrary(page, slug)
  const fileSubject = `unggahan ${marker}`
  const fileText = `Retur ${marker} harus menyertakan bukti pembayaran.`
  const uploads: string[] = []
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === '/bff/knowledge/uploads') uploads.push(request.method())
  })
  await page.getByLabel('Berkas sumber').setInputFiles({
    name: 'retur.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from(fileText),
  })
  const upload = page.locator('form').filter({ has: page.getByLabel('Berkas sumber') })
  await expect(upload.getByText('Tinjau berkas')).toBeVisible()
  await expect(upload.getByText(fileText, { exact: true })).toBeVisible()
  await upload.getByLabel('Subjek').fill(fileSubject)
  expect(uploads).toEqual([])
  const publication = page.waitForResponse('**/bff/knowledge/uploads')
  await upload.getByRole('button', { name: 'Terbitkan berkas' }).click()
  const response = await publication
  expect(response.status(), response.ok() ? undefined : (await response.json()).error.message).toBe(
    200,
  )
  await expect(page.getByText('Berkas diterbitkan', { exact: true })).toBeVisible({
    timeout: 20000,
  })
  expect(uploads).toEqual(['POST'])
  await page.getByLabel('Kata kunci').fill(fileSubject)
  const uploaded = page.getByRole('row').filter({ hasText: fileSubject })
  await uploaded.getByRole('button', { name: 'Sumber' }).click()
  await expect(page.getByRole('dialog')).toContainText(fileText)
  await expect(page.getByRole('dialog')).toContainText('retur.txt')
})

test('demo admin cannot read the library or publish documents', async ({ page }) => {
  const requests: string[] = []
  page.on('request', (request) => {
    if (new URL(request.url()).pathname.startsWith('/bff/knowledge/')) requests.push(request.url())
  })
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByRole('textbox', { name: 'Sandi' }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
  await page.goto('/knowledge')
  await expect(page.getByText('Peran ruang kerja tidak diizinkan')).toBeVisible()
  await expect(page.getByLabel('Isi dokumen')).toHaveCount(0)
  await expect(page.getByLabel('Berkas sumber')).toHaveCount(0)
  await expect(page.getByLabel('Kata kunci')).toHaveCount(0)
  expect(requests).toEqual([])
})
