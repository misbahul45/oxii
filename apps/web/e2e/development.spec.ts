import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const credentials = Object.fromEntries(
  readFileSync('/workspace/.oxii-demo-credentials', 'utf8')
    .trim()
    .split('\n')
    .map((line) => {
      const separator = line.indexOf('=')
      return [line.slice(0, separator), line.slice(separator + 1)]
    }),
)

function credential(name: string): string {
  const value = credentials[name]
  if (!value) throw new Error(`Missing demo credential: ${name}`)
  return value
}

test('unauthenticated users are redirected to login', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login\?next=/)
})

test('a demo user signs in and completes a job', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Password').fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
  await expect(page.getByRole('heading', { name: 'Dashboard', level: 1 })).toHaveCSS(
    'font-family',
    /space.?grotesk/i,
  )
  await expect(page.getByText('Total Jobs', { exact: true })).toHaveCSS(
    'font-family',
    /geist(?![\s_-]*mono)/i,
  )
  await page.goto('/copilot')
  await page.getByLabel('Task Description').fill('Analyze the local development workflow')
  await page.getByRole('button', { name: 'Submit Task' }).click()
  await expect(page.getByText('completed', { exact: true })).toBeVisible({ timeout: 30000 })
  await page.goto('/dashboard')
  const cell = page.getByRole('table').getByRole('cell', { name: 'completed' }).first()
  await expect(cell).toHaveCSS('font-family', /geist(?![\s_-]*mono)/i)
  await page.setViewportSize({ width: 360, height: 800 })
  await expect
    .poll(() =>
      page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    )
    .toBe(0)
})
