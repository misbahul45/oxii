import { expect, test } from '@playwright/test'

test('cancellation keeps the trial quota and survives a reload', async ({ page, baseURL }) => {
  const email = process.env.OXII_CANCEL_EMAIL
  const password = process.env.OXII_CANCEL_PASSWORD
  test.skip(!email || !password, 'Requires a fresh local cancellation fixture')
  if (!baseURL || !['localhost', '127.0.0.1'].includes(new URL(baseURL).hostname))
    throw new Error('Local only')
  const headers = { Origin: new URL(baseURL).origin }
  expect(
    (await page.request.post('/bff/auth/login', { headers, data: { email, password } })).ok(),
  ).toBe(true)
  await page.goto('/billing')
  await page.getByRole('button', { name: 'Start free trial' }).click()
  await expect(page.getByText('50 remaining')).toBeVisible()
  await page.getByRole('button', { name: 'Cancel at period end' }).click()
  await page.getByRole('button', { name: 'Confirm cancellation' }).click()
  await expect(page.getByText('Cancellation scheduled', { exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByText('50 remaining')).toBeVisible()
  await expect(page.getByText(/Cancellation scheduled for/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Choose Starter' })).toHaveCount(0)
})

test('E2E-SUB-001 review plan and retain pending payment on reload', async ({ page, baseURL }) => {
  const email = process.env.OXII_SUB_EMAIL
  const password = process.env.OXII_SUB_PASSWORD
  test.skip(!email || !password, 'Requires a fresh local subscription fixture')
  if (!baseURL || !['localhost', '127.0.0.1'].includes(new URL(baseURL).hostname))
    throw new Error('Local only')
  const headers = { Origin: new URL(baseURL).origin }
  expect(
    (await page.request.post('/bff/auth/login', { headers, data: { email, password } })).ok(),
  ).toBe(true)
  await page.goto('/billing')
  await page.getByRole('button', { name: 'Start free trial' }).click()
  await page.getByRole('button', { name: 'Choose Starter' }).click()
  await expect(page.getByRole('dialog')).toContainText('Starter')
  await page.getByRole('button', { name: 'Confirm change' }).click()
  await expect(page.getByText('Pending payment', { exact: true }).first()).toBeVisible()
  await page.setViewportSize({ width: 375, height: 812 })
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.reload()
  await expect(page.getByText('No active quota for this period.')).toBeVisible()
  await expect(page.getByText('Plan change requested')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})
