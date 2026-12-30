import { expect, test } from '@playwright/test'

test('local workspace owner can read an active return policy and its source', async ({ page }) => {
  test.setTimeout(90000)
  const password = process.env.OXII_LAB_PASSWORD
  if (!password) throw new Error('Local lab password required')
  await page.goto('http://localhost:3000/login')
  await page.getByLabel('Email').fill('owner@oxii-lab.local')
  await page.getByRole('textbox', { name: 'Sandi' }).fill(password)
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/dashboard/, { timeout: 30000 })
  await page.goto('http://localhost:3000/copilot')
  await expect(page.getByRole('heading', { name: 'Copilot' })).toBeVisible()
  await expect(page.getByLabel('Subjek')).toHaveValue('retur')
  await page.getByLabel('Pertanyaan').fill('Apa syarat retur?')
  await page.getByRole('button', { name: 'Tanya Copilot' }).click()
  await expect(
    page.getByText('Sertakan nomor pesanan dan bukti pembelian saat mengajukan retur.').first(),
  ).toBeVisible({ timeout: 15000 })
  await expect(page.getByRole('heading', { name: 'Sitasi' })).toBeVisible()
  await expect(page.locator('blockquote').first()).toContainText('Sertakan nomor pesanan')
  await expect(page.getByText('Aktivitas bukti')).toBeVisible()
  await expect(page.getByText(/1 sumber aktif ditemukan/)).toBeVisible()
  for (const width of [360, 768, 1280]) {
    await page.setViewportSize({ width, height: 800 })
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  }
  await page.getByLabel('Subjek').fill('stok')
  await page.getByLabel('Pertanyaan').fill('Apa stok yang tersedia?')
  await page.getByRole('button', { name: 'Tanya Copilot' }).click()
  await expect(page.getByText('Bukti belum cukup untuk menjawab')).toBeVisible({
    timeout: 15000,
  })
})
