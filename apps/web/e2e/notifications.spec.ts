import { expect, test } from '@playwright/test'

const EMAIL = process.env.OXII_E2E_EMAIL ?? process.env.OXII_DEMO_EMAIL ?? ''
const PASSWORD = process.env.OXII_E2E_PASSWORD ?? process.env.OXII_DEMO_PASSWORD ?? ''

test('FG-35 notifications mark-as-read decrements unread once and preferences persist', async ({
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

  await page.goto('/notifications')
  await expect(page.getByRole('heading', { name: 'Notifikasi' })).toBeVisible()
  await expect(page.getByTestId('unread-count')).not.toHaveText('-')
  const beforeCount = Number.parseInt(
    (await page.getByTestId('unread-count').textContent()) ?? '0',
    10,
  )
  expect(beforeCount).toBeGreaterThanOrEqual(1)

  await page.getByRole('button', { name: 'Tandai dibaca' }).first().click()
  await expect(page.getByTestId('unread-count')).toHaveText(String(beforeCount - 1))

  await page.reload()
  await expect(page.getByTestId('unread-count')).toHaveText(String(beforeCount - 1))

  await page.goto('/notifications/preferences')
  await expect(page.getByRole('heading', { name: 'Preferensi Notifikasi' })).toBeVisible()
  const toggle = page.locator('#pref-system_updates-email')
  const before = await toggle.getAttribute('aria-checked')
  await toggle.click()
  await page.getByRole('button', { name: /Simpan Preferensi/i }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/tersimpan/i)

  await page.reload()
  await expect(page.locator('#pref-system_updates-email')).toHaveAttribute(
    'aria-checked',
    before === 'true' ? 'false' : 'true',
  )

  expect(consoleErrors).toEqual([])
})
