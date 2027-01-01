import { expect, test } from '@playwright/test'

const EMAIL = process.env.OXII_E2E_EMAIL ?? process.env.OXII_DEMO_EMAIL ?? ''
const PASSWORD = process.env.OXII_E2E_PASSWORD ?? process.env.OXII_DEMO_PASSWORD ?? ''
const TARGET_APPROVAL_ID = process.env.OXII_E2E_APPROVAL_ID ?? ''

test('FG-22 approval queue displays pending card and revision route updates status', async ({
  page,
}) => {
  if (!EMAIL || !PASSWORD || !TARGET_APPROVAL_ID) {
    throw new Error('OXII_E2E_EMAIL, OXII_E2E_PASSWORD, and OXII_E2E_APPROVAL_ID are required')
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

  await page.goto('/approval')
  await expect(page.getByRole('heading', { name: 'Persetujuan Tindakan' })).toBeVisible()
  await expect(page.getByTestId('pending-count')).not.toHaveText('-')
  const beforeCount = Number.parseInt(
    (await page.getByTestId('pending-count').textContent()) ?? '0',
    10,
  )
  expect(beforeCount).toBeGreaterThanOrEqual(1)

  await page.goto(`/approvals/${TARGET_APPROVAL_ID}/revision`)
  await expect(page.getByRole('heading', { name: 'Minta Revisi Usulan' })).toBeVisible()
  await page.locator('#revision-reason').fill('Perlu bukti biaya tambahan E2E')
  await page.getByRole('button', { name: /Kirim Permintaan Revisi/i }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/selesai|tercatat/i)

  await page.goto('/approval')
  await expect(page.getByTestId('pending-count')).toHaveText(String(beforeCount - 1))

  expect(consoleErrors).toEqual([])
})
