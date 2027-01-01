import { test, expect } from '@playwright/test'
import { signIn } from './d3-auth'

test('USER can check limits without reserving any usage', async ({ page }) => {
  await signIn(page)
  await page.goto('/business/usage')
  const count = page.getByLabel('Jumlah permintaan')
  await count.fill('1000000000')
  await page.getByRole('button', { name: 'Periksa batas' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Permintaan ditolak' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Lihat paket' })).toHaveAttribute('href', '/billing')
})
