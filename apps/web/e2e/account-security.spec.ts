import { readFileSync } from 'node:fs'
import { expect, test, type Page, type Route } from '@playwright/test'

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

const CURRENT_SESSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'
const OTHER_SESSION_ID = '8b2d4c11-6e5a-4f39-bd21-7c8d9e0f1a2b'
const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/

const CURRENT_SESSION = {
  id: CURRENT_SESSION_ID,
  created_at: '2026-01-05T10:00:00+00:00',
  expires_at: '2026-01-12T10:00:00+00:00',
  current: true,
}

const OTHER_SESSION = {
  id: OTHER_SESSION_ID,
  created_at: '2026-01-04T22:15:00Z',
  expires_at: '2026-01-11T22:15:00Z',
  current: false,
}

const SOLE_OWNER_CONFLICT = {
  error: {
    code: 'ACCOUNT_OWNERSHIP_CONFLICT',
    message: 'Akun masih menjadi pemilik tunggal ruang kerja aktif. Pindahkan kepemilikan dulu.',
  },
  request_id: 'stub-deactivate-conflict',
}

const DESTRUCTIVE_PATHS = new Set(['/bff/auth/sessions/revoke', '/bff/auth/account/deactivate'])

type Captured = {
  path: string
  method: string
  idempotencyKey: string | null
  body: string
}

type MockResponse = { status: number; payload: unknown }

type BffHandlers = {
  sessions: () => MockResponse
  revoke?: (call: Captured) => MockResponse
  deactivate?: (call: Captured) => MockResponse
}

type BffCalls = {
  sessions: Captured[]
  revoke: Captured[]
  deactivate: Captured[]
  blocked: Captured[]
}

async function signIn(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
}

function capture(route: Route): Captured {
  const request = route.request()
  return {
    path: new URL(request.url()).pathname,
    method: request.method(),
    idempotencyKey: request.headers()['idempotency-key'] ?? null,
    body: request.postData() ?? '',
  }
}

async function fulfill(route: Route, response: MockResponse): Promise<void> {
  await route.fulfill({
    status: response.status,
    contentType: 'application/json',
    body: JSON.stringify(response.payload),
  })
}

async function mockBff(page: Page, handlers: BffHandlers): Promise<BffCalls> {
  const calls: BffCalls = { sessions: [], revoke: [], deactivate: [], blocked: [] }

  await page.route('**/bff/auth/**', async (route) => {
    const call = capture(route)

    if (call.path === '/bff/auth/sessions' && call.method === 'GET') {
      calls.sessions.push(call)
      await fulfill(route, handlers.sessions())
      return
    }

    if (call.path === '/bff/auth/sessions/revoke' && call.method === 'POST' && handlers.revoke) {
      calls.revoke.push(call)
      await fulfill(route, handlers.revoke(call))
      return
    }

    if (
      call.path === '/bff/auth/account/deactivate' &&
      call.method === 'POST' &&
      handlers.deactivate
    ) {
      calls.deactivate.push(call)
      await fulfill(route, handlers.deactivate(call))
      return
    }

    if (DESTRUCTIVE_PATHS.has(call.path)) {
      calls.blocked.push(call)
      await route.abort('blockedbyclient')
      return
    }

    await route.continue()
  })

  return calls
}

test('revoking another session updates the list and leaves the current session intact', async ({
  page,
}) => {
  await signIn(page)

  let sessions = [CURRENT_SESSION, OTHER_SESSION]

  const calls = await mockBff(page, {
    sessions: () => ({
      status: 200,
      payload: { data: { sessions }, request_id: 'stub-sessions' },
    }),
    revoke: (call) => {
      const body = JSON.parse(call.body || '{}') as { session_id?: string }
      const target = body.session_id ?? ''
      if (!target) {
        return {
          status: 400,
          payload: {
            error: { code: 'INVALID_BODY', message: 'session_id required' },
            request_id: 'stub-revoke-invalid',
          },
        }
      }
      sessions = sessions.filter((session) => session.id !== target)
      return {
        status: 200,
        payload: { data: { session_id: target, revoked: true }, request_id: 'stub-revoke' },
      }
    },
  })

  await page.goto('/account/security')

  const list = page.getByRole('list', { name: 'Sesi aktif' })
  await expect(page.getByRole('heading', { name: 'Keamanan akun', level: 1 })).toBeVisible()
  await expect(list.getByRole('listitem')).toHaveCount(2)
  await expect(list).toContainText('Perangkat lain')
  await expect(list).toContainText('Sesi ini')
  await expect(list.getByRole('button', { name: 'Sign out' })).toBeVisible()
  expect(calls.sessions).toHaveLength(1)

  await list.getByRole('button', { name: /^Cabut sesi dibuat / }).click()

  const revokeDialog = page.getByRole('alertdialog')
  await expect(revokeDialog).toContainText('Cabut sesi ini?')
  expect(calls.revoke).toHaveLength(0)

  await revokeDialog.getByRole('button', { name: 'Cabut sesi', exact: true }).click()

  await expect.poll(() => calls.revoke.length).toBe(1)
  expect(calls.revoke[0]?.body).toBe(JSON.stringify({ session_id: OTHER_SESSION_ID }))
  expect(calls.revoke[0]?.idempotencyKey).toMatch(UUID_V4)

  await expect(list.getByRole('listitem')).toHaveCount(1)
  await expect(list).not.toContainText('Perangkat lain')
  await expect(list).toContainText('Sesi ini')
  await expect(list.getByRole('button', { name: 'Sign out' })).toBeVisible()
  await expect.poll(() => calls.sessions.length).toBe(2)
  await expect(
    page.getByText('Sesi lain dicabut. Perangkat itu harus masuk lagi.').first(),
  ).toBeVisible()
  expect(calls.blocked).toHaveLength(0)
})

test('deactivation requires the confirmation phrase and surfaces the sole owner conflict', async ({
  page,
}) => {
  await signIn(page)

  const calls = await mockBff(page, {
    sessions: () => ({
      status: 200,
      payload: { data: { sessions: [CURRENT_SESSION] }, request_id: 'stub-sessions' },
    }),
    deactivate: () => ({ status: 409, payload: SOLE_OWNER_CONFLICT }),
  })

  await page.goto('/account/security')

  const list = page.getByRole('list', { name: 'Sesi aktif' })
  await expect(page.getByRole('heading', { name: 'Keamanan akun', level: 1 })).toBeVisible()
  await expect(list).toContainText('Sesi ini')

  await page.getByRole('button', { name: 'Nonaktifkan akun', exact: true }).click()

  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText('Nonaktifkan akun')

  const confirm = dialog.getByRole('button', { name: 'Nonaktifkan akun permanen' })
  const phrase = dialog.getByLabel('Ketik NONAKTIFKAN untuk mengonfirmasi')

  await expect(confirm).toBeDisabled()

  await phrase.fill('NONAKTIF')
  await expect(confirm).toBeDisabled()
  expect(calls.deactivate).toHaveLength(0)

  await phrase.fill('nonaktifkan')
  await expect(confirm).toBeEnabled()

  await confirm.click()

  await expect.poll(() => calls.deactivate.length).toBe(1)
  expect(calls.deactivate[0]?.body).toBe('')
  expect(calls.deactivate[0]?.idempotencyKey).toMatch(UUID_V4)

  await expect(dialog.getByRole('alert')).toContainText('pemilik tunggal ruang kerja aktif')
  await expect(dialog).toBeVisible()
  await expect(confirm).toBeEnabled()
  await expect(page).toHaveURL(/\/account\/security$/)

  await confirm.click()

  await expect.poll(() => calls.deactivate.length).toBe(2)
  expect(calls.deactivate[1]?.idempotencyKey).toBe(calls.deactivate[0]?.idempotencyKey)
  await expect(dialog.getByRole('alert')).toContainText('pemilik tunggal ruang kerja aktif')

  await dialog.getByRole('button', { name: 'Close' }).click()
  await expect(dialog).toBeHidden()

  await expect(list.getByRole('listitem')).toHaveCount(1)
  await expect(list).toContainText('Sesi ini')
  await expect(list.getByRole('button', { name: 'Sign out' })).toBeVisible()
  expect(calls.blocked).toHaveLength(0)
})
