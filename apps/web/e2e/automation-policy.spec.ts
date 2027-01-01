import { expect, test } from '@playwright/test'

const EMAIL = process.env.OXII_E2E_EMAIL ?? process.env.OXII_DEMO_EMAIL ?? ''
const PASSWORD = process.env.OXII_E2E_PASSWORD ?? process.env.OXII_DEMO_PASSWORD ?? ''

test('FG-34 automation policy create, reject negative, create draft, and activate revision', async ({
  page,
}) => {
  if (!EMAIL || !PASSWORD) {
    throw new Error('OXII_E2E_EMAIL and OXII_E2E_PASSWORD are required')
  }
  const consoleErrors: string[] = []
  page.on('console', (message) => {
    if (message.type() === 'error') consoleErrors.push(message.text())
  })

  await page.goto('/login')
  await page.getByLabel('Email').fill(EMAIL)
  await page.getByLabel('Sandi', { exact: true }).fill(PASSWORD)
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'))

  await page.goto('/automation-policy')
  await expect(page.getByRole('heading', { name: 'Kebijakan Otomatisasi' })).toBeVisible()

  await page.locator('#spending-limit').fill('-100')
  await page.getByRole('button', { name: /Simpan & Aktifkan/i }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/negatif/i)

  await page.locator('#spending-limit').fill('15000000')
  await page.locator('#approval-threshold').fill('3000000')
  await page.locator('#policy-reason').fill('Uji batas aktif E2E')
  await page.getByRole('button', { name: /Simpan & Aktifkan/i }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/aktif/i)

  await page.locator('#activate-immediately').click()
  await page.locator('#spending-limit').fill('20000000')
  await page.locator('#approval-threshold').fill('4000000')
  await page.locator('#policy-reason').fill('Draf aktivasi E2E')
  await page.getByRole('button', { name: /Simpan Draf/i }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/Draf/i)

  await page.getByRole('link', { name: /Kelola Aktivasi Revisi/i }).click()
  await expect(page.getByRole('heading', { name: 'Aktivasi Revisi Kebijakan' })).toBeVisible()
  await page
    .getByRole('button', { name: /^Aktifkan$/i })
    .first()
    .click()
  await page.getByRole('button', { name: /Konfirmasi Aktivasi/i }).click()
  await expect(page.getByText(/Tidak ada revisi draf/i)).toBeVisible()

  await page.goto('/automation-policy')
  await expect(page.getByText('20.000.000').first()).toBeVisible()
  await expect(page.getByText('Digantikan').first()).toBeVisible()

  expect(consoleErrors).toEqual([])
})
