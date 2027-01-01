import { readFileSync } from 'node:fs'
import { expect, test, type Page, type Response as PwResponse } from '@playwright/test'

function loadDemoCredentials(): Record<string, string> {
  if (process.env.OXII_DEMO_EMAIL && process.env.OXII_DEMO_PASSWORD) {
    return {
      OXII_DEMO_EMAIL: process.env.OXII_DEMO_EMAIL,
      OXII_DEMO_PASSWORD: process.env.OXII_DEMO_PASSWORD,
    }
  }
  return Object.fromEntries(
    readFileSync('/workspace/.oxii-demo-credentials', 'utf8')
      .trim()
      .split('\n')
      .map((line) => {
        const separator = line.indexOf('=')
        return [line.slice(0, separator), line.slice(separator + 1)]
      }),
  )
}

function credential(name: string): string {
  const value = loadDemoCredentials()[name]
  if (!value) throw new Error(`Missing demo credential: ${name}`)
  return value
}

async function signIn(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
}

test('live retired team routes load cleanly and all 10 retired BFF endpoints return 410 no-store', async ({
  page,
  context,
  baseURL,
}) => {
  const consoleErrors: string[] = []
  const pageErrors: string[] = []
  const serverErrors: string[] = []

  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text())
  })
  page.on('pageerror', (err) => {
    pageErrors.push(String(err))
  })
  page.on('response', (res: PwResponse) => {
    if (res.status() >= 500) serverErrors.push(`${res.status()} ${res.url()}`)
  })

  const origin = baseURL ?? 'http://localhost:3000'
  const unauthActivity = await context.request.get(`${origin}/bff/team/activity`)
  expect(unauthActivity.status()).toBe(401)
  expect(unauthActivity.headers()['cache-control'] ?? '').toContain('no-store')

  await signIn(page)

  await page.goto('/team')
  await expect(page.getByRole('heading', { level: 1, name: 'Tim & Kolaborasi' })).toBeVisible()
  await expect(page.getByText('Diarsipkan')).toBeVisible()
  await expect(
    page
      .getByTestId('team-audit-list')
      .or(page.getByText('Belum ada riwayat aktivitas tim yang tersimpan untuk bisnis ini.')),
  ).toBeVisible()

  await page.goto('/team/invitations')
  await expect(
    page.getByRole('heading', { level: 1, name: 'Undangan tim sudah ditutup' }),
  ).toBeVisible()

  await page.goto('/team/members/remove')
  await expect(
    page.getByRole('heading', { level: 1, name: 'Penghapusan anggota sudah ditutup' }),
  ).toBeVisible()

  const fakeId = '11111111-1111-4111-8111-111111111111'
  const key = crypto.randomUUID()
  const mutationHeaders = {
    origin,
    'content-type': 'application/json',
    'idempotency-key': key,
  }

  const retiredResponses = [
    await context.request.post(`${origin}/bff/team/requests`, {
      headers: mutationHeaders,
      data: { email: 'x@example.test', role: 'staff', expires_in_hours: 72 },
    }),
    await context.request.get(`${origin}/bff/team/invitations`),
    await context.request.post(`${origin}/bff/team/invitations/${fakeId}/revoke`, {
      headers: mutationHeaders,
      data: { expected_version: 1 },
    }),
    await context.request.post(`${origin}/bff/team/invitations/accept`, {
      headers: mutationHeaders,
      data: { token: 'a'.repeat(32) },
    }),
    await context.request.post(`${origin}/bff/team/invitations/reject`, {
      headers: mutationHeaders,
      data: { token: 'a'.repeat(32) },
    }),
    await context.request.get(`${origin}/bff/team/members`),
    await context.request.patch(`${origin}/bff/team/members/${fakeId}/role`, {
      headers: mutationHeaders,
      data: { role: 'staff', expected_version: 1 },
    }),
    await context.request.post(`${origin}/bff/team/members/${fakeId}/remove`, {
      headers: mutationHeaders,
      data: { expected_version: 1 },
    }),
    await context.request.get(`${origin}/bff/team/permissions`),
    await context.request.patch(`${origin}/bff/team/permissions`, {
      headers: mutationHeaders,
      data: { role: 'staff', permission: 'team:view_activity', granted: true },
    }),
  ]

  for (const res of retiredResponses) {
    expect(res.status(), `expected 410 on ${res.url()}`).toBe(410)
    expect(res.headers()['cache-control'] ?? '', `expected no-store on ${res.url()}`).toContain(
      'no-store',
    )
    const body = (await res.json()) as { error?: { code?: string }; request_id?: string }
    expect(body.error?.code).toBe('WORKSPACE_UNAVAILABLE')
    expect(body.request_id).toBeTruthy()
  }

  const activity = await context.request.get(`${origin}/bff/team/activity?limit=10&offset=0`)
  expect(activity.status()).toBe(200)
  expect(activity.headers()['cache-control'] ?? '').toContain('no-store')

  const badQuery = await context.request.get(`${origin}/bff/team/activity?limit=-1&offset=0`)
  expect(badQuery.status()).toBe(400)
  expect(badQuery.headers()['cache-control'] ?? '').toContain('no-store')

  expect(consoleErrors).toEqual([])
  expect(pageErrors).toEqual([])
  expect(serverErrors).toEqual([])
})
