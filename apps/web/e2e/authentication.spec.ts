import { expect, test } from '@playwright/test'

const TOKEN = 'v1.9f8c1b7e5d3a4c2b8a6f0e1d2c3b4a59'

test('registration cannot submit credentials before hydration', async ({ browser, baseURL }) => {
  const page = await browser.newPage({ baseURL, javaScriptEnabled: false })
  await page.goto('/authentication')
  await expect(page.getByRole('form', { name: 'Buat akun OXII' })).toHaveAttribute('method', 'post')
  await expect(page.getByRole('button', { name: 'Buat akun' })).toBeDisabled()
  await page.close()
})

test('auth stays centered and usable on narrow and wide screens', async ({ page }) => {
  for (const path of ['/login', '/authentication', '/auth/email/verify']) {
    await page.goto(path)
    const heading = page.getByRole('heading', { level: 1 })
    await expect(heading).toBeVisible()
    for (const width of [320, 768, 1440]) {
      await page.setViewportSize({ width, height: 568 })
      const card = page.locator('main [data-slot="card"]')
      await expect(card).toBeVisible()
      const bounds = await card.evaluate((node) => {
        const { left, right } = node.getBoundingClientRect()
        return { left, right: document.documentElement.clientWidth - right }
      })
      expect(bounds.left).toBeGreaterThanOrEqual(16)
      expect(Math.abs(bounds.left - bounds.right)).toBeLessThan(1)
      const link = card.getByRole('link').last()
      await link.scrollIntoViewIfNeeded()
      await expect(link).toBeInViewport()
      await link.click({ trial: true })
    }
  }
})

test('the landing call to action opens the registration form', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Get started' }).first().click()

  await expect(page).toHaveURL(/\/authentication$/)
  await expect(page.getByRole('heading', { name: 'Buat akun OXII', level: 1 })).toBeVisible()
  await expect(page.getByLabel('Sandi', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Ulangi sandi')).toBeVisible()
})

test('registration rejects a short password before any request leaves the page', async ({
  page,
}) => {
  let requests = 0
  page.on('request', (request) => {
    if (request.url().includes('/bff/auth/register')) requests += 1
  })
  await page.goto('/authentication')
  await page.getByLabel('Email').fill('pendaftar@oxii.local')
  await page.getByLabel('Sandi', { exact: true }).fill('pendek')
  await page.getByLabel('Ulangi sandi').fill('pendek')
  await page.getByRole('button', { name: 'Buat akun' }).click()

  await expect(page.getByText('Sandi minimal 12 karakter')).toBeVisible()
  expect(requests).toBe(0)
})

test('the verification link reads its token from the fragment and removes it from the url', async ({
  page,
}) => {
  await page.goto(`/auth/email/verify#token=${TOKEN}`)

  await expect(page.getByRole('button', { name: 'Verifikasi email' })).toBeVisible()
  await expect(page.getByText('Tautan tidak lengkap')).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => window.location.hash)).toBe('')
  await expect(page.getByRole('button', { name: 'Verifikasi email' })).toBeVisible()
  expect(await page.content()).not.toContain(TOKEN)
})

test('the old reset confirmation page redirects to login without a token', async ({ page }) => {
  await page.goto('/auth/password/reset')

  expect(new URL(page.url()).pathname).toBe('/login')
  await expect(page.getByRole('heading', { name: 'Masuk ke OXII', level: 1 })).toBeVisible()
})

test('the old reset confirmation page redirects to login with a token', async ({ page }) => {
  await page.goto(`/auth/password/reset#token=${TOKEN}`)

  expect(new URL(page.url()).pathname).toBe('/login')
  await expect(page.getByRole('heading', { name: 'Masuk ke OXII', level: 1 })).toBeVisible()
})

test('the old forgot-password page redirects to login', async ({ page }) => {
  await page.goto('/authentication/lupa-kata-sandi')

  expect(new URL(page.url()).pathname).toBe('/login')
  await expect(page.getByRole('heading', { name: 'Masuk ke OXII', level: 1 })).toBeVisible()
})

test('the login form no longer shows a forgot-password link', async ({ page }) => {
  await page.goto('/login')

  await expect(page.getByRole('link', { name: 'Lupa sandi?' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Masuk', exact: true })).toBeVisible()
})

test('both reset BFF endpoints answer 410 with no-store', async ({ page }) => {
  const reset = await page.request.post('/bff/auth/password/reset', {
    headers: {
      'content-type': 'application/json',
      'idempotency-key': '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90',
    },
    data: { email: 'pendaftar@oxii.local' },
  })
  expect(reset.status()).toBe(410)
  expect(reset.headers()['cache-control']).toContain('no-store')
  expect(await reset.json()).toMatchObject({ error: { code: 'PASSWORD_RESET_DISABLED' } })

  const confirm = await page.request.post('/bff/auth/password/reset/confirm', {
    headers: {
      'content-type': 'application/json',
      'idempotency-key': '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90',
    },
    data: { token: TOKEN, password: 'sandi-baru-panjang-123' },
  })
  expect(confirm.status()).toBe(410)
  expect(confirm.headers()['cache-control']).toContain('no-store')
  expect(await confirm.json()).toMatchObject({ error: { code: 'PASSWORD_RESET_DISABLED' } })
})

test('verifying sends one request with a stable idempotency key and reports success', async ({
  page,
}) => {
  const sent: { headers: Record<string, string>; body: string }[] = []
  await page.route('**/bff/auth/email/verify', async (route) => {
    const request = route.request()
    sent.push({ headers: request.headers(), body: request.postData() ?? '' })
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ data: { status: 'active' }, request_id: 'stub-request-id' }),
    })
  })

  await page.goto(`/auth/email/verify#token=${TOKEN}`)
  await page.getByRole('button', { name: 'Verifikasi email' }).click()

  await expect(page.getByText('Email terverifikasi')).toBeVisible()
  expect(sent).toHaveLength(1)
  expect(sent[0]?.headers['idempotency-key']).toMatch(
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
  )
  expect(sent[0]?.body).toBe(JSON.stringify({ token: TOKEN }))
})

test('registration success shows the immediate sign-in call to action and one keyed request', async ({
  page,
}) => {
  const sent: { headers: Record<string, string>; body: string }[] = []
  await page.route('**/bff/auth/register', async (route) => {
    const request = route.request()
    sent.push({ headers: request.headers(), body: request.postData() ?? '' })
    await route.fulfill({
      status: 202,
      contentType: 'application/json',
      body: JSON.stringify({
        data: { status: 'registration_accepted' },
        request_id: 'stub-request-id',
      }),
    })
  })

  await page.goto('/authentication')
  await page.getByLabel('Email').fill('pendaftar@oxii.local')
  await page.getByLabel('Sandi', { exact: true }).fill('sandi-panjang-123')
  await page.getByLabel('Ulangi sandi').fill('sandi-panjang-123')
  await page.getByRole('button', { name: 'Buat akun' }).click()

  await expect(page.getByText('Pendaftaran diterima')).toBeVisible()
  await expect(page.getByText('pendaftar@oxii.local')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Masuk sekarang' })).toHaveAttribute('href', '/login')
  await expect(page.getByText(/verifikasi email/i)).toHaveCount(0)
  expect(sent).toHaveLength(1)
  expect(sent[0]?.headers['idempotency-key']).toMatch(
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
  )
  expect(sent[0]?.body).toBe(
    JSON.stringify({ email: 'pendaftar@oxii.local', password: 'sandi-panjang-123' }),
  )
})

test('a legacy pending verification answer still shows the old notice', async ({ page }) => {
  await page.route('**/bff/auth/register', async (route) => {
    await route.fulfill({
      status: 202,
      contentType: 'application/json',
      body: JSON.stringify({
        data: { status: 'pending_verification' },
        request_id: 'stub-request-id',
      }),
    })
  })

  await page.goto('/authentication')
  await page.getByLabel('Email').fill('lama@oxii.local')
  await page.getByLabel('Sandi', { exact: true }).fill('sandi-panjang-123')
  await page.getByLabel('Ulangi sandi').fill('sandi-panjang-123')
  await page.getByRole('button', { name: 'Buat akun' }).click()

  await expect(page.getByText('Akun menunggu verifikasi email')).toBeVisible()
  await expect(page.getByText('lama@oxii.local')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Masuk sekarang' })).toHaveCount(0)
})
