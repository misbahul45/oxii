import { test, expect } from '@playwright/test'
import { signIn } from './d3-auth'

test('USER grants read access, disconnects and leaves a write request pending', async ({
  page,
}) => {
  await signIn(page)
  await page.goto('/integrations')
  const ref = 'catalog-' + Date.now()
  async function connect(label: string, provider: string) {
    await page
      .getByText(label, { exact: true })
      .first()
      .locator('..')
      .getByRole('button', { name: 'Hubungkan' })
      .click()
    await page.getByLabel('Referensi akun eksternal').fill(ref)
    await page.getByRole('button', { name: 'Izinkan koneksi baca' }).click()
    return page.getByTestId('integration-' + provider).filter({ hasText: ref })
  }
  const connected = await connect('Shopee Catalog', 'shopee_catalog')
  await expect(connected).toContainText('Terhubung')
  await expect(connected).toContainText('Baca katalog')
  await connected.getByRole('button', { name: 'Putuskan' }).click()
  await expect(connected).toContainText('Terputus')
  const pending = await connect('Marketplace Sync Pro', 'marketplace_sync_pro')
  await expect(pending).toContainText('Tertunda')
  await page.reload()
  await expect(connected).toContainText('Terputus')
  await expect(pending).toContainText('Tertunda')
})
