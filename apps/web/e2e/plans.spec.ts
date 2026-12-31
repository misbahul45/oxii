import { expect, test } from '@playwright/test'

test('plans require an authenticated session', async ({ page }) => {
  await page.goto('/admin/plans')
  await expect(page).toHaveURL(/\/login\?next=%2Fadmin%2Fplans/i)
  expect((await page.request.get('/bff/plans')).status()).toBe(401)
})

test('login cannot send credentials in the URL before hydration', async ({ browser, baseURL }) => {
  const page = await browser.newPage({ javaScriptEnabled: false, baseURL })
  await page.goto('/login')
  await expect(page.locator('form:has(#password)')).toHaveAttribute('method', 'post')
  await expect(page.locator('button[type="submit"]')).toBeDisabled()
  await page.close()
})

test('USER cannot access the platform catalog or its mutation', async ({ page, baseURL }) => {
  const email = process.env.OXII_USER_EMAIL
  const password = process.env.OXII_USER_PASSWORD
  test.skip(!email || !password, 'Requires a local USER fixture')
  if (!baseURL || !['localhost', '127.0.0.1'].includes(new URL(baseURL).hostname)) {
    throw new Error('Use an isolated local test database')
  }
  const login = await page.request.post('/bff/auth/login', {
    data: { email, password },
    headers: { Origin: new URL(baseURL).origin },
  })
  expect(login.ok()).toBe(true)
  const pageResponse = await page.goto('/admin/plans')
  expect(pageResponse?.status()).toBe(404)
  expect((await page.request.get('/bff/plans')).status()).toBe(403)
  const write = await page.request.post('/bff/plans', {
    headers: { Origin: new URL(baseURL).origin, 'Idempotency-Key': crypto.randomUUID() },
    data: {
      plan_id: '30000000-0000-4000-8000-000000000003',
      expected_version: 1,
      effective_at: null,
      price: { amount: '123000', currency: 'IDR' },
      reason: 'Unauthorized change',
      confirm: true,
    },
  })
  expect(write.status()).toBe(403)
  expect((await write.json()).error.code).toBe('FORBIDDEN')
})

test('E2E-PLN-001 ADMIN can review a price and inspect recorded terms', async ({
  page,
  baseURL,
}) => {
  const email = process.env.OXII_ADMIN_EMAIL
  const password = process.env.OXII_ADMIN_PASSWORD
  test.skip(!email || !password, 'Requires a local ADMIN fixture')
  if (!baseURL || !['localhost', '127.0.0.1'].includes(new URL(baseURL).hostname)) {
    throw new Error('Use an isolated local test database')
  }
  await page.goto('/login')
  await page.locator('#email').fill(email!)
  await page.locator('#password').fill(password!)
  await page.locator('button[type="submit"]').click()
  await expect(page).toHaveURL(/\/admin\/plans$/)
  await page.getByRole('button', { name: /^Professional / }).click()
  await page.getByRole('button', { name: 'Edit plan' }).click()
  const price = page.getByLabel('Monthly price (IDR)')
  const original = await price.inputValue()
  const updated = original === '275000' ? '275001' : '275000'
  await price.fill(updated)
  await page.getByLabel('Reason for change').fill('Review updated pricing')
  await page.getByRole('button', { name: 'Review changes' }).click()
  await expect(page.getByRole('button', { name: 'Confirm changes' })).toBeVisible()
  await page.getByRole('button', { name: 'Confirm changes' }).click()
  await expect(page.getByText(/Professional version \d+ saved/)).toBeVisible()
  await page.reload()
  await expect(page.getByRole('button', { name: /^Professional / })).toContainText(
    `Rp${Number(updated).toLocaleString('en-US')}`,
  )
  await page.getByRole('button', { name: 'View full history' }).click()
  await page
    .getByRole('button', { name: /View Professional.*Version/ })
    .nth(1)
    .click()
  await expect(page.getByRole('dialog')).toContainText(
    `Rp${Number(original).toLocaleString('en-US')}`,
  )
  await expect(page.getByRole('dialog')).toContainText('Reason for change')
  await page.keyboard.press('Escape')
  await page.setViewportSize({ width: 375, height: 812 })
  await page.getByRole('button', { name: 'Back to plans' }).click()
  await page.getByRole('button', { name: 'Change color theme' }).click()
  await page.getByRole('menuitemradio', { name: 'Dark' }).click()
  await expect(page.locator('html')).toHaveClass(/dark/)
  await page.getByRole('button', { name: 'Compare plans' }).click()
  await expect(page.getByRole('heading', { name: 'Monthly limits' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
  await page.getByRole('button', { name: 'Professional', exact: true }).click()
  await page.getByRole('button', { name: 'Edit plan' }).click()
  const toggle = page.getByRole('switch', { name: 'AI requests' })
  const enabled = await toggle.isChecked()
  await toggle.click()
  if (!enabled) await page.getByLabel('AI requests limit').fill('2500')
  await page.getByLabel('Reason for change').fill('Review access')
  await page.getByRole('button', { name: 'Review changes' }).click()
  await page.getByRole('button', { name: 'Confirm changes' }).click()
  await expect(page.getByText(/Professional version \d+ saved/)).toBeVisible()
  await page.reload()
  await page.getByRole('button', { name: 'Edit plan' }).click()
  await expect(toggle).toBeChecked({ checked: !enabled })
})
