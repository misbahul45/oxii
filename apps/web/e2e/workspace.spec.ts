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

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/
const ALPHA_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const BETA_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'

const WORKSPACE_ALPHA = {
  id: ALPHA_ID,
  tenant_id: ALPHA_ID,
  name: 'Toko Alpha',
  slug: 'toko-alpha',
  workspace_slug: 'toko-alpha',
  status: 'active',
  version: 1,
  membership_role: 'owner',
  membership_status: 'active',
  currency: 'IDR',
  timezone: 'Asia/Jakarta',
  business_hours: {},
  branches: [{ id: '3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e6f', name: 'Alpha HQ', code: 'ALP-01' }],
}

const WORKSPACE_BETA = {
  id: BETA_ID,
  tenant_id: BETA_ID,
  name: 'Toko Beta',
  slug: 'toko-beta',
  workspace_slug: 'toko-beta',
  status: 'active',
  version: 2,
  membership_role: 'admin',
  membership_status: 'active',
  currency: 'IDR',
  timezone: 'Asia/Makassar',
  business_hours: {},
  branches: [{ id: '4d5e6f7a-8b9c-4d0e-9f1a-2b3c4d5e6f7a', name: 'Beta HQ', code: 'BET-01' }],
}

const WORKSPACE_UNAVAILABLE = {
  error: {
    code: 'WORKSPACE_UNAVAILABLE',
    message: 'Workspace is unavailable or access has been revoked',
  },
  request_id: 'stub-workspace-unavailable',
}

type Captured = {
  path: string
  method: string
  idempotencyKey: string | null
  body: string
}

type MockResponse = { status: number; payload: unknown }

async function signIn(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi').fill(credential('OXII_DEMO_PASSWORD'))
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

test('selecting a workspace by slug sends UUID v4 Idempotency-Key and surfaces revoked error', async ({
  page,
}) => {
  await signIn(page)

  let active = WORKSPACE_ALPHA
  const selectCalls: Captured[] = []

  await page.route('**/bff/workspace**', async (route) => {
    const call = capture(route)

    if (call.path === '/bff/workspaces/current' && call.method === 'GET') {
      await fulfill(route, { status: 200, payload: { data: active, request_id: 'stub-current' } })
      return
    }

    if (call.path === '/bff/workspaces' && call.method === 'GET') {
      await fulfill(route, {
        status: 200,
        payload: {
          data: {
            items: [WORKSPACE_ALPHA, WORKSPACE_BETA].map((workspace) => ({
              id: workspace.id,
              name: workspace.name,
              slug: workspace.slug,
              status: workspace.status,
              version: workspace.version,
              membership_role: workspace.membership_role,
              membership_status: workspace.membership_status,
            })),
            total: 2,
            limit: 20,
            offset: 0,
          },
          request_id: 'stub-list',
        },
      })
      return
    }

    if (call.path === '/bff/workspace/requests' && call.method === 'POST') {
      selectCalls.push(call)
      const body = JSON.parse(call.body || '{}') as { slug?: string }
      if (body.slug === 'revoked-slug') {
        await fulfill(route, { status: 403, payload: WORKSPACE_UNAVAILABLE })
        return
      }
      active = WORKSPACE_BETA
      await fulfill(route, {
        status: 200,
        payload: {
          data: { status: 'active', workspace: active, event_type: 'workspace.active.v1' },
          request_id: 'stub-select',
        },
      })
      return
    }

    await route.continue()
  })

  await page.goto('/workspace')
  await expect(page.getByText('Toko Alpha')).toBeVisible()

  await page.getByLabel(/slug/i).fill('revoked-slug')
  await page.getByRole('button', { name: /pilih|select/i }).click()

  await expect.poll(() => selectCalls.length).toBe(1)
  expect(selectCalls[0]?.idempotencyKey).toMatch(UUID_V4)
  await expect(page.locator('[data-slot="alert"]')).toContainText(
    /unavailable|revoked|tidak tersedia/i,
  )
  await expect(page.getByText('ALP-01')).toBeVisible()

  await page.getByLabel(/slug/i).fill('toko-beta')
  await page.getByRole('button', { name: /pilih|select/i }).click()

  await expect.poll(() => selectCalls.length).toBe(2)
  expect(selectCalls[1]?.idempotencyKey).toMatch(UUID_V4)
  expect(selectCalls[1]?.idempotencyKey).not.toBe(selectCalls[0]?.idempotencyKey)
  await expect(page.getByRole('heading', { name: 'Toko Beta' })).toBeVisible()
  await expect(page.getByText('BET-01')).toBeVisible()
  await expect(page.getByText('ALP-01')).toHaveCount(0)
})

test('switching active workspace on /workspaces/switch sends Idempotency-Key and isolates data', async ({
  page,
}) => {
  await signIn(page)

  let active = WORKSPACE_ALPHA
  const switchCalls: Captured[] = []

  await page.route('**/bff/workspace**', async (route) => {
    const call = capture(route)

    if (call.path === '/bff/workspaces/current' && call.method === 'GET') {
      await fulfill(route, { status: 200, payload: { data: active, request_id: 'stub-current' } })
      return
    }

    if (call.path === '/bff/workspaces' && call.method === 'GET') {
      await fulfill(route, {
        status: 200,
        payload: {
          data: {
            items: [WORKSPACE_ALPHA, WORKSPACE_BETA].map((workspace) => ({
              id: workspace.id,
              name: workspace.name,
              slug: workspace.slug,
              status: workspace.status,
              version: workspace.version,
              membership_role: workspace.membership_role,
              membership_status: workspace.membership_status,
            })),
            total: 2,
            limit: 20,
            offset: 0,
          },
          request_id: 'stub-list',
        },
      })
      return
    }

    if (call.path === `/bff/workspaces/${BETA_ID}/switch` && call.method === 'POST') {
      switchCalls.push(call)
      active = WORKSPACE_BETA
      await fulfill(route, {
        status: 200,
        payload: {
          data: { status: 'active', workspace: active, event_type: 'workspace.switched.v1' },
          request_id: 'stub-switch',
        },
      })
      return
    }

    await route.continue()
  })

  await page.goto('/workspaces/switch')
  await expect(page.getByText('Toko Beta')).toBeVisible()

  await page.getByRole('button', { name: 'Beralih ke Toko Beta', exact: true }).click()

  await expect.poll(() => switchCalls.length).toBe(1)
  expect(switchCalls[0]?.idempotencyKey).toMatch(UUID_V4)
  await expect(page.getByText('BET-01')).toBeVisible()
  await expect(page.getByText('ALP-01')).toHaveCount(0)
})
