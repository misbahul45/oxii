import { randomUUID } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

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

test('editor publication is searchable, cited, and can be revised', async ({ page }) => {
  test.setTimeout(90000)
  const slug = process.env.OXII_KNOWLEDGE_SLUG
  if (!slug) throw new Error('Local knowledge workspace slug required')
  const marker = randomUUID().slice(0, 8)
  const subject = `retur e2e ${marker}`
  const firstContent = `Panduan ${marker} memerlukan nomor pesanan.`
  const revisedContent = `Panduan ${marker} memerlukan nomor pesanan dan nota.`

  await page.goto('/login')
  await page.getByLabel('Email').fill(`editor@${slug}.local`)
  await page.getByLabel('Sandi').fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })

  await page.goto('/knowledge')
  await expect(page.getByRole('heading', { name: 'Pengetahuan' })).toBeVisible()
  await page.getByLabel('Subjek').fill(subject)
  await page.getByLabel('Isi dokumen').fill(firstContent)
  await page.getByRole('button', { name: 'Terbitkan revisi' }).click()
  await expect(page.getByText(/berhasil diterbitkan/i)).toBeVisible()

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
  await expect(page.getByText(/revisi v2.*berhasil diterbitkan/i)).toBeVisible()
  await expect(page.getByText(revisedContent)).toBeVisible()
  await expect(page.getByText(firstContent)).toHaveCount(0)
  await row.getByRole('button', { name: 'Sumber' }).click()
  await expect(page.getByRole('dialog')).toContainText(revisedContent)
  await expect(page.getByRole('dialog')).toContainText('v2')
})
