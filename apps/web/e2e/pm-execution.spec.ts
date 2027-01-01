import { readFileSync } from 'node:fs'
import { expect, test, type Page, type Route } from '@playwright/test'

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/
const ACTION_ID = '00000000-0000-4000-8000-000000000001'
const EXECUTION_ID = '00000000-0000-4000-8000-000000000002'
const DECISION_ID = '00000000-0000-4000-8000-000000000003'
const PRODUCT_ID = '00000000-0000-4000-8000-000000000004'
const APPLY_STEP_ID = '00000000-0000-4000-8000-000000000005'
const VERIFY_STEP_ID = '00000000-0000-4000-8000-000000000006'
const WORKSPACE_ID = '00000000-0000-4000-8000-000000000007'
const TENANT_ID = '00000000-0000-4000-8000-000000000008'
const USER_ID = '00000000-0000-4000-8000-000000000009'
const RETRY_PATH = `/bff/executions/${EXECUTION_ID}/retry`

const USER = {
  id: USER_ID,
  tenant_id: TENANT_ID,
  email: 'owner@toko.test',
  role: 'USER',
}

const WORKSPACE = {
  id: WORKSPACE_ID,
  tenant_id: TENANT_ID,
  name: 'Toko Maju',
  slug: 'toko-maju',
  workspace_slug: 'toko-maju',
  status: 'active',
  version: 1,
  membership_role: 'USER',
  membership_status: 'active',
  currency: 'IDR',
  timezone: 'Asia/Jakarta',
  business_hours: {},
  branches: [],
}

const APPLY_STEP = {
  step_id: APPLY_STEP_ID,
  name: 'apply_price_change',
  status: 'completed',
  attempts: 1,
  max_attempts: 3,
  lease_until: null,
}

const FAILED_VERIFY_STEP = {
  step_id: VERIFY_STEP_ID,
  name: 'verify_price',
  status: 'failed',
  attempts: 1,
  max_attempts: 3,
  lease_until: null,
}

const COMPLETED_EXECUTION = {
  execution_id: EXECUTION_ID,
  action_id: ACTION_ID,
  status: 'completed',
  decision_id: DECISION_ID,
  policy_version: '3',
  result: {
    kind: 'price_change',
    product_id: PRODUCT_ID,
    from_amount: 12000,
    to_amount: 15000,
    reason: 'Menyesuaikan margin',
  },
  steps: [APPLY_STEP],
}

const FAILED_EXECUTION = {
  ...COMPLETED_EXECUTION,
  status: 'failed',
  steps: [APPLY_STEP, FAILED_VERIFY_STEP],
}

const RETRIED_EXECUTION = {
  execution_id: EXECUTION_ID,
  status: 'completed',
  steps: [
    APPLY_STEP,
    {
      ...FAILED_VERIFY_STEP,
      status: 'completed',
      attempts: 2,
    },
  ],
}

type Captured = {
  path: string
  method: string
  idempotencyKey: string | null
  body: string
}

type Calls = {
  execute: Captured[]
  retry: Captured[]
  unexpected: Captured[]
}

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

async function signIn(page: Page, baseURL: string | undefined): Promise<void> {
  if (!baseURL || !['localhost', '127.0.0.1'].includes(new URL(baseURL).hostname)) {
    throw new Error('Use an isolated local test stack')
  }
  const credentials = loadDemoCredentials()
  const email = credentials.OXII_DEMO_EMAIL
  const password = credentials.OXII_DEMO_PASSWORD
  if (!email || !password) throw new Error('Missing local demo credentials')
  const response = await page.request.post('/bff/auth/login', {
    data: { email, password },
    headers: { Origin: new URL(baseURL).origin },
  })
  expect(response.status(), 'local demo login').toBe(200)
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

async function fulfill(route: Route, payload: unknown): Promise<void> {
  await route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify(payload),
  })
}

async function installBffFixtures(
  page: Page,
  execution: unknown,
  retry: unknown | null,
  calls: Calls,
): Promise<void> {
  await page.route('**/bff/**', async (route) => {
    const request = route.request()
    const path = new URL(request.url()).pathname
    const method = request.method()

    if (method === 'GET' && path === '/bff/auth/session') {
      await fulfill(route, { data: { user: USER }, request_id: 'stub-session' })
      return
    }
    if (method === 'GET' && path === '/bff/workspaces/current') {
      await fulfill(route, { data: WORKSPACE, request_id: 'stub-workspace' })
      return
    }
    if (method === 'POST' && path === '/bff/execution/requests') {
      calls.execute.push(capture(route))
      await fulfill(route, { data: execution, request_id: 'stub-execute' })
      return
    }
    if (method === 'POST' && path === RETRY_PATH && retry !== null) {
      calls.retry.push(capture(route))
      await fulfill(route, { data: retry, request_id: 'stub-retry' })
      return
    }

    calls.unexpected.push(capture(route))
    await route.abort('failed')
  })
}

async function openExecution(
  page: Page,
  baseURL: string | undefined,
  execution: unknown,
  retry: unknown | null,
): Promise<Calls> {
  await signIn(page, baseURL)
  const calls: Calls = { execute: [], retry: [], unexpected: [] }
  await installBffFixtures(page, execution, retry, calls)
  await page.goto('/execution')
  await expect(page.getByRole('heading', { name: 'Eksekusi', level: 1 })).toBeVisible()
  await expect(page.getByLabel('ID aksi')).toBeVisible()
  return calls
}

function resultCard(page: Page) {
  return page.locator('[data-slot="card"]').filter({ hasText: 'Hasil eksekusi' })
}

test('E2E-EXE-001 shows approved execution evidence from one intercepted command', async ({
  page,
  baseURL,
}) => {
  const calls = await openExecution(page, baseURL, COMPLETED_EXECUTION, null)

  await page.getByLabel('ID aksi').fill(ACTION_ID)
  await page.getByRole('button', { name: 'Jalankan eksekusi', exact: true }).click()

  const card = resultCard(page)
  await expect(card).toBeVisible()
  await expect(card).toContainText(`Keputusan ${DECISION_ID}`)
  await expect(card).toContainText('versi kebijakan 3')
  await expect(card).toContainText('12000 menjadi 15000')
  await expect(card).toContainText('Menyesuaikan margin')
  const applyStep = card.locator('li').filter({ hasText: 'apply_price_change' })
  await expect(applyStep).toContainText('completed')
  await expect(applyStep).toContainText('percobaan 1/3')
  await expect(page.getByRole('button', { name: 'Coba lagi langkah gagal' })).toHaveCount(0)

  expect(calls.execute).toHaveLength(1)
  const executeCall = calls.execute[0]
  expect(executeCall?.path).toBe('/bff/execution/requests')
  expect(executeCall?.method).toBe('POST')
  expect(executeCall?.idempotencyKey).toMatch(UUID_V4)
  expect(executeCall?.body).toBe(
    JSON.stringify({ workspace_slug: 'toko-maju', action_id: ACTION_ID }),
  )
  expect(calls.retry).toHaveLength(0)
  expect(calls.unexpected).toEqual([])
})

test('E2E-EXE-002 resumes only the failed step with an intercepted retry', async ({
  page,
  baseURL,
}) => {
  const calls = await openExecution(page, baseURL, FAILED_EXECUTION, RETRIED_EXECUTION)

  await page.getByLabel('ID aksi').fill(ACTION_ID)
  await page.getByRole('button', { name: 'Jalankan eksekusi', exact: true }).click()

  const card = resultCard(page)
  const title = card.locator('[data-slot="card-title"]')
  const applyStep = card.locator('li').filter({ hasText: 'apply_price_change' })
  const verifyStep = card.locator('li').filter({ hasText: 'verify_price' })
  await expect(card).toBeVisible()
  await expect(title).toContainText('failed')
  await expect(applyStep).toContainText('completed')
  await expect(applyStep).toContainText('percobaan 1/3')
  await expect(verifyStep).toContainText('failed')
  await expect(verifyStep).toContainText('percobaan 1/3')

  const retryButton = page.getByRole('button', { name: 'Coba lagi langkah gagal', exact: true })
  await expect(retryButton).toBeVisible()
  await retryButton.click()

  await expect(title).toContainText('completed')
  await expect(title).not.toContainText('failed')
  await expect(applyStep).toContainText('completed')
  await expect(applyStep).toContainText('percobaan 1/3')
  await expect(verifyStep).toContainText('completed')
  await expect(verifyStep).toContainText('percobaan 2/3')
  await expect(retryButton).toHaveCount(0)

  expect(calls.execute).toHaveLength(1)
  expect(calls.retry).toHaveLength(1)
  const retryCall = calls.retry[0]
  expect(retryCall?.path).toBe(RETRY_PATH)
  expect(retryCall?.method).toBe('POST')
  expect(retryCall?.idempotencyKey).toMatch(UUID_V4)
  expect(retryCall?.body).toBe(JSON.stringify({ workspace_slug: 'toko-maju' }))
  expect(calls.unexpected).toEqual([])
})
