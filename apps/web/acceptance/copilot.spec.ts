import { expect, test } from '@playwright/test'

test('local workspace owner can read an active return policy and its source', async ({ page }) => {
  test.setTimeout(90000)
  const password = process.env.OXII_LAB_PASSWORD
  if (!password) throw new Error('Local lab password required')
  await page.goto('http://localhost:3000/login')
  await page.getByLabel('Email').fill('owner@oxii-lab.local')
  await page.getByLabel('Sandi').fill(password)
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/dashboard/, { timeout: 30000 })
  await page.goto('http://localhost:3000/copilot')
  await page.getByLabel('Workspace', { exact: true }).fill('oxii-lab')
  await page.getByLabel('Pertanyaan').fill('Apa syarat retur?')
  await page.getByRole('button', { name: 'Tanya Copilot' }).click()
  await expect(page.getByText(/Sertakan nomor pesanan/)).toBeVisible({ timeout: 15000 })
  await page.getByRole('button', { name: 'Buka sumber 1' }).click()
  await expect(page.getByRole('blockquote')).toContainText('Versi 1')
  for (const width of [360, 768, 1280]) {
    await page.setViewportSize({ width, height: 800 })
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  }
  await page.getByLabel('Topik dokumen').fill('format')
  await expect(page.getByRole('blockquote')).toHaveCount(0)
  await page.getByLabel('Pertanyaan').fill('Apa format?')
  await page.getByRole('button', { name: 'Tanya Copilot' }).click()
  await expect(page.getByText('IDR', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Buka sumber 1' }).click()
  await expect(page.getByRole('blockquote')).toContainText('format · Versi 1')
  await page.getByLabel('Workspace', { exact: true }).fill('workspace-tanpa-akses')
  await page.getByRole('button', { name: 'Tanya Copilot' }).click()
  await expect(page.getByText('Periksa nama workspace dan izin akun Anda.')).toBeVisible()
  await expect(page.getByText('IDR', { exact: true })).toHaveCount(0)
})
