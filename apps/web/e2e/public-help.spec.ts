import { expect, test } from '@playwright/test'

test('visitors can reach help and privacy from the landing footer', async ({ page }) => {
  await page.goto('/')
  const footer = page.getByRole('contentinfo')
  await footer.getByRole('link', { name: 'Help', exact: true }).click()
  await expect(page).toHaveURL(/\/help$/)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await page.getByRole('link', { name: 'Back to home' }).click()
  await footer.getByRole('link', { name: 'Privacy', exact: true }).click()
  await expect(page).toHaveURL(/\/help#privacy$/)
  await expect(page.locator('#privacy')).toBeInViewport()
  await expect(page.locator('#privacy')).toContainText(/consent/i)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    await page.evaluate(() => document.documentElement.clientWidth),
  )
})

test('repeated public reads do not create a session or expose private settings', async ({
  request,
}) => {
  const key = crypto.randomUUID()
  for (let attempt = 0; attempt < 2; attempt++) {
    const response = await request.get('/help', {
      headers: {
        'Idempotency-Key': key,
        'X-Request-Id': crypto.randomUUID(),
        'X-Correlation-Id': crypto.randomUUID(),
      },
      maxRedirects: 0,
    })
    expect(response.status()).toBe(200)
    expect(response.headers()['set-cookie'] ?? '').not.toContain('oxii_session=')
    const html = await response.text()
    expect(html).toContain('id="privacy"')
    expect(html).not.toMatch(/account_id|business_id|tenant_id|oxii_session/)
  }
  const settings = await request.get('/settings/privacy', { maxRedirects: 0 })
  expect(settings.status()).toBe(307)
  expect(settings.headers().location).toMatch(/\/login\?next=%2Fsettings%2Fprivacy$/)
})
