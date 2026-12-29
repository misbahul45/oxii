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

test('settings sends one private attachment after authentication', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi').fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/)
  await page.goto('/settings')
  const rejected = await page.evaluate(async () => {
    const body = new FormData()
    body.append('file', new File([], 'empty.txt'))
    const response = await fetch('/bff/uploads', { method: 'POST', body })
    return { status: response.status, code: (await response.json()).error.code }
  })
  expect(rejected).toEqual({ status: 400, code: 'INVALID_FILE' })
  const url = 'https://example.ufs.sh/f/test?signature=example'
  const uploads: string[] = []
  await page.route('**/bff/uploads', async (route) => {
    uploads.push(route.request().postDataBuffer()?.toString() ?? '')
    await route.fulfill({
      status: 201,
      json: { data: { key: 'test', name: 'nota.txt', size: 4, url }, request_id: 'request-123' },
    })
  })
  await page.getByLabel('Berkas', { exact: true }).setInputFiles({
    name: 'nota.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('nota'),
  })
  await page.getByRole('button', { name: /unggah berkas/i }).click()
  await expect(page.getByRole('link', { name: /unduh berkas/i })).toHaveAttribute('href', url)
  expect(uploads).toHaveLength(1)
  expect(uploads[0]).toContain('name="file"; filename="nota.txt"')
})

test('a demo user signs in and completes a job', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi').fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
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
