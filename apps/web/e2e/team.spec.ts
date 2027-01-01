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

function attachMonitors(page: Page) {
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

  return {
    assertClean(context: string) {
      expect(consoleErrors, `console errors on ${context}`).toEqual([])
      expect(pageErrors, `page errors on ${context}`).toEqual([])
      expect(serverErrors, `5xx responses on ${context}`).toEqual([])
    },
  }
}

async function setTheme(page: Page, theme: 'light' | 'dark'): Promise<string> {
  await page.evaluate((value) => {
    window.localStorage.setItem('theme', value)
  }, theme)
  await page.reload({ waitUntil: 'domcontentloaded' })
  await expect(page.locator('main h1')).toBeVisible()
  const isDark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
  expect(isDark, `expected theme ${theme}`).toBe(theme === 'dark')
  return page.evaluate(() => window.getComputedStyle(document.body).backgroundColor)
}

async function assertTeamDomClean(page: Page, context: string): Promise<void> {
  const audit = await page.evaluate(() => {
    const html = document.documentElement
    const overflow = html.scrollWidth > html.clientWidth + 1
    const isDark = html.classList.contains('dark')
    let yellowMutedCount = 0
    let glassCount = 0
    const tinyTargets: string[] = []

    for (const el of document.querySelectorAll('*')) {
      const style = window.getComputedStyle(el)
      if (style.display === 'none' || style.visibility === 'hidden') continue
      if (!isDark && style.backgroundColor === 'rgb(255, 252, 200)') {
        yellowMutedCount += 1
      }
      if (
        (el.getAttribute('data-slot') === 'card' || el.tagName === 'HEADER') &&
        style.backdropFilter &&
        style.backdropFilter !== 'none'
      ) {
        glassCount += 1
      }
    }

    const nestedCards = document.querySelectorAll('[data-slot="card"] [data-slot="card"]').length
    const main = document.querySelector('main')
    const mainText = main?.innerText ?? ''

    if (main) {
      for (const el of main.querySelectorAll('a, button')) {
        const rect = el.getBoundingClientRect()
        if (rect.width === 0 || rect.height === 0) continue
        if (rect.width < 24 || rect.height < 24) {
          tinyTargets.push(`${el.tagName}:${Math.round(rect.width)}x${Math.round(rect.height)}`)
        }
      }
    }

    return { overflow, yellowMutedCount, glassCount, nestedCards, mainText, tinyTargets }
  })

  expect(audit.overflow, `horizontal overflow on ${context}`).toBe(false)
  expect(audit.yellowMutedCount, `legacy yellow #fffcc8 muted on ${context}`).toBe(0)
  expect(audit.glassCount, `glassmorphism on ${context}`).toBe(0)
  expect(audit.nestedCards, `nested cards on ${context}`).toBe(0)
  expect(audit.tinyTargets, `WCAG target size < 24px on ${context}`).toEqual([])
  for (const leak of [
    'team_invitation',
    'workspace_membership',
    'team.invited.v1',
    'team.role_updated.v1',
    'WORKSPACE_UNAVAILABLE',
  ]) {
    expect(audit.mainText, `raw token "${leak}" leaked on ${context}`).not.toContain(leak)
  }
}

test('retired team pages render Bahasa Indonesia archive with pagination and theme parity', async ({
  page,
}) => {
  const monitors = attachMonitors(page)
  const retiredRequests: string[] = []
  try {
    await signIn(page)

    await page.route('**/bff/team/**', async (route) => {
      const url = new URL(route.request().url())
      if (url.pathname === '/bff/team/activity') {
        const offset = Number(url.searchParams.get('offset') ?? '0')
        const items = Array.from({ length: offset === 0 ? 50 : 10 }, (_, idx) => ({
          id: `00000000-0000-4000-8000-${String(offset + idx).padStart(12, '0')}`,
          action: offset === 0 && idx === 0 ? 'team.invited.v1' : 'team.role_updated.v1',
          resource_type: offset === 0 && idx === 0 ? 'team_invitation' : 'workspace_membership',
          resource_id: '8b9c0d1e-2f3a-4b4c-9d5e-6f7a8b9c0d1e',
          actor_user_id: null,
          details:
            offset === 0 && idx === 0
              ? { email: 'staf@toko.id', role: 'staff' }
              : { previous_role: 'staff', role: 'manager' },
          created_at: '2026-12-20T08:00:00Z',
        }))
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          headers: { 'cache-control': 'no-store' },
          body: JSON.stringify({
            data: { items, total: 60, limit: 50, offset },
            request_id: 'req-e2e-team-archive',
          }),
        })
        return
      }
      retiredRequests.push(url.pathname)
      await route.fulfill({
        status: 410,
        contentType: 'application/json',
        headers: { 'cache-control': 'no-store' },
        body: JSON.stringify({
          error: { code: 'WORKSPACE_UNAVAILABLE', message: 'Retired' },
          request_id: 'req-e2e-retired',
        }),
      })
    })

    await page.goto('/team')
    await expect(page.getByRole('heading', { level: 1, name: 'Tim & Kolaborasi' })).toBeVisible()
    await expect(page.getByTestId('team-audit-list')).toBeVisible()
    await expect(page.getByText('Undangan dikirim')).toBeVisible()
    await expect(page.getByText('Mengundang staf@toko.id sebagai Staf.')).toBeVisible()
    await expect(page.getByTestId('team-audit-range')).toHaveText(
      'Menampilkan 1–50 dari 60 catatan audit',
    )
    await page.getByRole('button', { name: 'Berikutnya' }).click()
    await expect(page.getByTestId('team-audit-range')).toHaveText(
      'Menampilkan 51–60 dari 60 catatan audit',
    )
    expect(retiredRequests).toEqual([])

    await page.goto('/team/invitations#token=legacy-secret-123')
    await expect(
      page.getByRole('heading', { level: 1, name: 'Undangan tim sudah ditutup' }),
    ).toBeVisible()
    await expect.poll(() => page.evaluate(() => window.location.hash)).toBe('')

    const viewports = [
      { width: 1440, height: 900 },
      { width: 1024, height: 768 },
      { width: 640, height: 800 },
      { width: 390, height: 844 },
    ] as const

    const bgByPath: Record<string, { light?: string; dark?: string }> = {}
    for (const theme of ['light', 'dark'] as const) {
      for (const path of ['/team', '/team/invitations', '/team/members/remove'] as const) {
        await page.goto(path, { waitUntil: 'domcontentloaded' })
        const bg = await setTheme(page, theme)
        bgByPath[path] = { ...bgByPath[path], [theme]: bg }
        if (path === '/team') {
          await expect(page.getByTestId('team-audit-list')).toBeVisible()
        }
        for (const viewport of viewports) {
          await page.setViewportSize(viewport)
          await assertTeamDomClean(page, `${path} ${theme} ${viewport.width}x${viewport.height}`)
          if (viewport.width === 390 && path === '/team') {
            await page.getByRole('button', { name: 'Buka navigasi' }).click()
            const sheet = page.getByRole('dialog')
            await expect(sheet).toBeVisible()
            await expect(sheet.getByText('Tema')).toBeVisible()
            await assertTeamDomClean(page, `${path} mobile-sheet ${theme} 390x844`)
            await page.keyboard.press('Escape')
            await expect(sheet).toBeHidden()
          }
        }
      }
    }

    for (const path of ['/team', '/team/invitations', '/team/members/remove'] as const) {
      expect(bgByPath[path]?.light, `light bg on ${path}`).toBeTruthy()
      expect(bgByPath[path]?.dark, `dark bg on ${path}`).toBeTruthy()
      expect(bgByPath[path]?.light, `theme bg diff on ${path}`).not.toBe(bgByPath[path]?.dark)
    }
  } finally {
    monitors.assertClean('retired team UI matrix')
  }
})
