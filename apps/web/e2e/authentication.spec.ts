import { expect, test } from '@playwright/test'

const TOKEN = 'v1.9f8c1b7e5d3a4c2b8a6f0e1d2c3b4a59'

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

test('the reset confirmation link without a token asks for a new one', async ({ page }) => {
  await page.goto('/auth/password/reset')

  await expect(page.getByText('Tautan tidak lengkap')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Minta tautan baru' })).toHaveAttribute(
    'href',
    '/authentication/lupa-kata-sandi',
  )
})

test('the reset confirmation link with a token asks for the new password only', async ({
  page,
}) => {
  await page.goto(`/auth/password/reset#token=${TOKEN}`)

  await expect(page.getByLabel('Sandi baru', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Ulangi sandi baru', { exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Simpan sandi baru' })).toBeVisible()
  await expect.poll(() => page.evaluate(() => window.location.hash)).toBe('')
})

test('the password reset request explains that the answer is generic', async ({ page }) => {
  await page.goto('/authentication/lupa-kata-sandi')

  await expect(page.getByRole('heading', { name: 'Atur ulang sandi', level: 1 })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Kirim tautan' })).toBeVisible()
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

test('a password reset request shows one generic answer and hides the address outcome', async ({
  page,
}) => {
  const sent: { headers: Record<string, string>; body: string }[] = []
  await page.route('**/bff/auth/password/reset', async (route) => {
    const request = route.request()
    sent.push({ headers: request.headers(), body: request.postData() ?? '' })
    await route.fulfill({
      status: 202,
      contentType: 'application/json',
      body: JSON.stringify({ data: { status: 'reset_requested' }, request_id: 'stub-request-id' }),
    })
  })

  await page.goto('/authentication/lupa-kata-sandi')
  await page.getByLabel('Email').fill('nobody@oxii.local')
  await page.getByRole('button', { name: 'Kirim tautan' }).click()

  await expect(page.getByText('Permintaan diterima')).toBeVisible()
  await expect(page.getByText('tidak ada cara memastikan')).toBeVisible()
  expect(sent).toHaveLength(1)
  expect(sent[0]?.headers['idempotency-key']).toMatch(
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
  )
  expect(sent[0]?.body).toBe(JSON.stringify({ email: 'nobody@oxii.local' }))
})

test('registration success shows the pending account and one keyed request', async ({ page }) => {
  const sent: { headers: Record<string, string>; body: string }[] = []
  await page.route('**/bff/auth/register', async (route) => {
    const request = route.request()
    sent.push({ headers: request.headers(), body: request.postData() ?? '' })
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
  await page.getByLabel('Email').fill('pendaftar@oxii.local')
  await page.getByLabel('Sandi', { exact: true }).fill('sandi-panjang-123')
  await page.getByLabel('Ulangi sandi').fill('sandi-panjang-123')
  await page.getByRole('button', { name: 'Buat akun' }).click()

  await expect(page.getByText('Akun menunggu verifikasi email')).toBeVisible()
  await expect(page.getByText('pendaftar@oxii.local')).toBeVisible()
  expect(sent).toHaveLength(1)
  expect(sent[0]?.headers['idempotency-key']).toMatch(
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
  )
  expect(sent[0]?.body).toBe(
    JSON.stringify({ email: 'pendaftar@oxii.local', password: 'sandi-panjang-123' }),
  )
})

test('reset confirmation saves the new password and sends one keyed request', async ({ page }) => {
  const sent: { headers: Record<string, string>; body: string }[] = []
  await page.route('**/bff/auth/password/reset/confirm', async (route) => {
    const request = route.request()
    sent.push({ headers: request.headers(), body: request.postData() ?? '' })
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ data: { status: 'password_reset' }, request_id: 'stub-request-id' }),
    })
  })

  await page.goto(`/auth/password/reset#token=${TOKEN}`)
  await expect(page.getByLabel('Sandi baru', { exact: true })).toBeVisible()
  await expect.poll(() => page.evaluate(() => window.location.hash)).toBe('')

  await page.getByLabel('Sandi baru', { exact: true }).fill('sandi-baru-panjang-123')
  await page.getByLabel('Ulangi sandi baru', { exact: true }).fill('sandi-baru-panjang-123')
  await page.getByRole('button', { name: 'Simpan sandi baru' }).click()

  await expect(page.getByText('Sandi baru diterima')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Masuk dengan sandi baru' })).toHaveAttribute(
    'href',
    '/login',
  )
  expect(page.url()).not.toContain(TOKEN)
  expect(sent).toHaveLength(1)
  expect(sent[0]?.headers['idempotency-key']).toMatch(
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
  )
  expect(sent[0]?.body).toBe(JSON.stringify({ token: TOKEN, password: 'sandi-baru-panjang-123' }))
})
