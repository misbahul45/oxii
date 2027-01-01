import { expect, test } from '@playwright/test'
import { signIn } from './d3-auth'

test('USER cannot enter platform administration', async ({ page }) => {
  await signIn(page)
  await page.goto('/admin/accounts')
  await expect(page).toHaveURL(/\/dashboard/)
})

test('ADMIN reaches the operations menu and cannot enter a business', async ({ page }) => {
  test.skip(
    !process.env.OXII_ADMIN_EMAIL || !process.env.OXII_ADMIN_PASSWORD,
    'Requires an isolated local ADMIN fixture',
  )
  await signIn(page, 'ADMIN')
  await expect(page.getByRole('link', { name: 'Akun pengguna' })).toHaveAttribute(
    'href',
    '/admin/accounts',
  )
  await page.goto('/multimodal')
  await expect(page).toHaveURL(/\/admin\/plans/)
})
