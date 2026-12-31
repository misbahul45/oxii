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

function attachRuntimeMonitors(page: Page) {
  const consoleErrors: string[] = []
  const pageErrors: string[] = []
  const unexpectedHttpErrors: string[] = []

  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text())
  })
  page.on('pageerror', (err) => {
    pageErrors.push(String(err))
  })
  page.on('response', (res: PwResponse) => {
    if (res.status() >= 400) unexpectedHttpErrors.push(`${res.status()} ${res.url()}`)
  })

  return {
    assertClean(context: string) {
      expect(consoleErrors, `console errors on ${context}`).toEqual([])
      expect(pageErrors, `page errors on ${context}`).toEqual([])
      expect(unexpectedHttpErrors, `unexpected HTTP >=400 responses on ${context}`).toEqual([])
    },
  }
}

async function waitForPaint(page: Page): Promise<void> {
  await page.evaluate(
    () =>
      new Promise<void>((resolve) => {
        requestAnimationFrame(() => requestAnimationFrame(() => resolve()))
      }),
  )
}

async function waitForAnimations(page: Page): Promise<void> {
  await page.evaluate(async () => {
    const animations = document.getAnimations()
    await Promise.allSettled(animations.map((animation) => animation.finished))
  })
}

async function setTheme(page: Page, theme: 'light' | 'dark'): Promise<void> {
  await page.evaluate((value) => {
    window.localStorage.setItem('theme', value)
  }, theme)
  await page.reload({ waitUntil: 'domcontentloaded' })
  await expect(page.locator('main h1')).toBeVisible()
  await waitForPaint(page)
  const isDark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
  expect(isDark, `expected theme ${theme}`).toBe(theme === 'dark')
}

async function assertNoDomAnomalies(page: Page, context: string): Promise<void> {
  await waitForPaint(page)
  const report = await page.evaluate(() => {
    const issues: string[] = []
    const docOverflow = document.documentElement.scrollWidth - document.documentElement.clientWidth
    if (docOverflow > 1) {
      issues.push(`document horizontal overflow: ${docOverflow}px`)
    }

    const hasHiddenAncestor = (el: Element): boolean => {
      let current: Element | null = el
      while (current) {
        const s = window.getComputedStyle(current)
        if (s.display === 'none' || s.visibility === 'hidden') return true
        current = current.parentElement
      }
      return false
    }

    const isVisible = (el: Element): boolean => {
      if (hasHiddenAncestor(el)) return false
      const style = window.getComputedStyle(el)
      if (Number(style.opacity) === 0) return false
      const rect = el.getBoundingClientRect()
      return rect.width > 0 || rect.height > 0
    }

    const checkOverlaps = (container: Element, scope: string): void => {
      const selector = 'a, button, [role="tab"], input, select, textarea, [role="combobox"]'
      const controls = Array.from(container.querySelectorAll(selector)).filter((el) => {
        if (!isVisible(el)) return false
        const rect = el.getBoundingClientRect()
        return rect.width > 0 && rect.height > 0
      })
      for (let i = 0; i < controls.length; i += 1) {
        const a = controls[i]
        if (!a) continue
        const ra = a.getBoundingClientRect()
        for (let j = i + 1; j < controls.length; j += 1) {
          const b = controls[j]
          if (!b) continue
          if (a.contains(b) || b.contains(a)) continue
          const rb = b.getBoundingClientRect()
          const overlapW = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left)
          const overlapH = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top)
          if (overlapW > 2 && overlapH > 2) {
            issues.push(
              `overlapping controls in ${scope}: "${a.textContent?.trim() || a.getAttribute('aria-label')}" and "${b.textContent?.trim() || b.getAttribute('aria-label')}"`,
            )
          }
        }
      }
    }

    for (const tablist of document.querySelectorAll('[role="tablist"]')) {
      if (!isVisible(tablist)) continue
      if (tablist.scrollWidth > tablist.clientWidth + 1) {
        issues.push(
          `tablist horizontal scrollbar: scrollWidth=${tablist.scrollWidth} clientWidth=${tablist.clientWidth}`,
        )
      }
      if (tablist.scrollHeight > tablist.clientHeight + 1) {
        issues.push(
          `tablist vertical scrollbar: scrollHeight=${tablist.scrollHeight} clientHeight=${tablist.clientHeight}`,
        )
      }
    }

    for (const tab of document.querySelectorAll('[role="tab"]')) {
      if (!isVisible(tab)) continue
      if (tab.scrollWidth > tab.clientWidth + 1) {
        issues.push(`tab clipped horizontally: ${tab.textContent?.trim()}`)
      }
      if (tab.scrollHeight > tab.clientHeight + 1) {
        issues.push(`tab clipped vertically: ${tab.textContent?.trim()}`)
      }
    }

    for (const el of document.querySelectorAll('main *')) {
      if (!(el instanceof HTMLElement)) continue
      if (!isVisible(el)) continue
      const style = window.getComputedStyle(el)
      if (
        (style.overflowX === 'auto' || style.overflowX === 'scroll') &&
        el.scrollWidth > el.clientWidth + 1
      ) {
        issues.push(
          `unexpected horizontal scroll on <${el.tagName.toLowerCase()}> "${el.textContent?.trim().slice(0, 32)}"`,
        )
      }
    }

    const header = document.querySelector('header')
    if (header && isVisible(header)) {
      const headerRect = header.getBoundingClientRect()
      for (const item of header.querySelectorAll('a, button')) {
        if (!isVisible(item)) continue
        const rect = item.getBoundingClientRect()
        if (rect.left < headerRect.left - 1 || rect.right > headerRect.right + 1) {
          issues.push(
            `header item clipped horizontally: ${item.textContent?.trim() || item.getAttribute('aria-label')}`,
          )
        }
        if (rect.top < headerRect.top - 1 || rect.bottom > headerRect.bottom + 1) {
          issues.push(
            `header item clipped vertically: ${item.textContent?.trim() || item.getAttribute('aria-label')}`,
          )
        }
        if (item.scrollWidth > item.clientWidth + 1) {
          issues.push(
            `header item text clipped: ${item.textContent?.trim() || item.getAttribute('aria-label')}`,
          )
        }
      }
      checkOverlaps(header, 'header')
    }

    const main = document.querySelector('main')
    if (main && isVisible(main)) {
      checkOverlaps(main, 'main')
      for (const el of main.querySelectorAll('h1, h2, h3, label, button, [data-slot="badge"]')) {
        if (!isVisible(el)) continue
        if (el.scrollWidth > el.clientWidth + 1 && el.getBoundingClientRect().width > 0) {
          const text = el.textContent?.trim().slice(0, 32)
          if (text) {
            issues.push(`clipped text on <${el.tagName.toLowerCase()}> "${text}"`)
          }
        }
      }
    }

    const dialog = document.querySelector('[role="dialog"]')
    if (dialog && isVisible(dialog)) {
      const dialogRect = dialog.getBoundingClientRect()
      if (dialogRect.left < -1 || dialogRect.right > window.innerWidth + 1) {
        issues.push('dialog overflows viewport horizontally')
      }
      if (dialog.scrollWidth > dialog.clientWidth + 1) {
        issues.push('dialog has horizontal scrollbar')
      }
      checkOverlaps(dialog, 'dialog')
    }

    for (const button of document.querySelectorAll('button')) {
      if (hasHiddenAncestor(button)) continue
      if (button.closest('[hidden], [aria-hidden="true"], .sr-only')) continue
      const rect = button.getBoundingClientRect()
      if (rect.width === 0 || rect.height === 0) {
        issues.push(
          `zero-size visible button: ${button.textContent?.trim() || button.getAttribute('aria-label') || 'unnamed'}`,
        )
      }
    }

    return issues
  })

  expect(report, `DOM anomalies on ${context}`).toEqual([])
}

type ProfileSnapshot = {
  business_name: string
  business_category: string
  details: {
    location: string | null
    description: string | null
    target_monthly_revenue: string | null
  }
  currency: 'IDR'
  timezone: string
  version: number
}

test('unauthenticated access to /workspace and /workspaces/switch redirects to /login', async ({
  page,
}) => {
  const monitor = attachRuntimeMonitors(page)
  try {
    await page.goto('/workspace')
    await expect(page).toHaveURL(/\/login/)

    await page.goto('/workspaces/switch')
    await expect(page).toHaveURL(/\/login/)
  } finally {
    monitor.assertClean('unauthenticated redirects')
  }
})

test('authenticated /workspaces/switch redirects cleanly to /workspace', async ({ page }) => {
  const monitor = attachRuntimeMonitors(page)
  try {
    await signIn(page)
    await page.goto('/workspaces/switch')
    await expect(page).toHaveURL(/\/workspace$/)
    await expect(page.getByTestId('tab-profile')).toBeVisible()
  } finally {
    monitor.assertClean('authenticated switch redirect')
  }
})

test('single-business profile editing, rename header sync, reload persistence, and isolation audit', async ({
  page,
}) => {
  const monitor = attachRuntimeMonitors(page)
  let original: ProfileSnapshot | null = null
  let modified = false

  try {
    await signIn(page)
    const profileResponsePromise = page.waitForResponse(
      (res) => res.url().endsWith('/bff/profile') && res.request().method() === 'GET',
    )
    await page.goto('/workspace')
    const profileResponse = await profileResponsePromise
    expect(profileResponse.status()).toBe(200)
    const envelope = (await profileResponse.json()) as { data: ProfileSnapshot }
    original = envelope.data

    const nav = page.getByRole('navigation', { name: 'Navigasi utama' })
    await expect(nav).toBeVisible()
    await expect(nav.getByRole('link', { name: 'Ruang usaha' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    await expect(page.getByRole('heading', { name: original.business_name })).toBeVisible()

    await expect(page.getByLabel(/slug/i)).toHaveCount(0)
    await expect(page.getByText(/ganti ruang kerja/i)).toHaveCount(0)
    await expect(page.getByRole('button', { name: /undang|hapus anggota|transfer/i })).toHaveCount(
      0,
    )

    const nextName = `${original.business_name} E2E`
    const nextLocation = 'Yogyakarta E2E'
    const nextDescription = 'Deskripsi uji persistensi bisnis tunggal E2E'
    const nextTimezone = original.timezone === 'Asia/Makassar' ? 'Asia/Jakarta' : 'Asia/Makassar'

    await page.getByLabel('Nama bisnis').fill(nextName)
    await page.getByLabel('Lokasi').fill(nextLocation)
    await page.getByLabel('Deskripsi singkat').fill(nextDescription)
    await page.getByLabel('Zona waktu').click()
    await page.getByRole('option', { name: nextTimezone, exact: true }).click()

    const savePromise = page.waitForResponse(
      (res) => res.url().endsWith('/bff/profile') && res.request().method() === 'POST',
    )
    await page.getByRole('button', { name: 'Simpan profil bisnis' }).click()
    const saveRes = await savePromise
    expect(saveRes.status()).toBe(200)
    modified = true

    await expect(page.getByRole('heading', { name: nextName })).toBeVisible()
    await expect(page.getByRole('link', { name: nextName, exact: true })).toBeVisible()

    await page.reload({ waitUntil: 'domcontentloaded' })
    await expect(page.getByRole('heading', { name: nextName })).toBeVisible()
    await expect(page.getByRole('link', { name: nextName, exact: true })).toBeVisible()
    await expect(page.getByLabel('Lokasi')).toHaveValue(nextLocation)
    await expect(page.getByLabel('Deskripsi singkat')).toHaveValue(nextDescription)
    await expect(page.getByLabel('Zona waktu')).toContainText(nextTimezone)

    await page.getByTestId('tab-isolation').click()
    await expect(page.getByTestId('isolation-ownership-status')).toHaveText('Terverifikasi')
    const rlsValue = Number.parseInt(
      (await page.getByTestId('isolation-rls-count').textContent())?.trim() ?? '0',
      10,
    )
    expect(rlsValue).toBeGreaterThanOrEqual(17)

    const auditPromise = page.waitForResponse(
      (res) => res.url().endsWith('/bff/isolation') && res.request().method() === 'POST',
    )
    await page.getByRole('button', { name: 'Verifikasi isolasi' }).click()
    const auditRes = await auditPromise
    expect(auditRes.status()).toBe(200)
    await expect(page.getByTestId('isolation-ownership-status')).toHaveText('Terverifikasi')
  } finally {
    if (modified && original) {
      const origin = new URL(page.url()).origin
      const latestRes = await page.request.get(`${origin}/bff/profile`)
      expect(latestRes.status(), 'cleanup GET /bff/profile must succeed').toBe(200)
      const latestJson = (await latestRes.json()) as { data: ProfileSnapshot }
      const restoreRes = await page.request.post(`${origin}/bff/profile`, {
        headers: {
          origin,
          'content-type': 'application/json',
          'idempotency-key': crypto.randomUUID(),
        },
        data: {
          expected_version: latestJson.data.version,
          business_name: original.business_name,
          business_category: original.business_category,
          location: original.details.location,
          description: original.details.description,
          target_monthly_revenue: original.details.target_monthly_revenue,
          currency: original.currency,
          timezone: original.timezone,
          confirm: true,
        },
      })
      expect(restoreRes.status(), 'cleanup POST /bff/profile must succeed').toBe(200)
    }
    monitor.assertClean('single-business profile lifecycle')
  }
})

test('workspace page passes DOM anomaly scan across viewports, themes, tabs, dialogs, and mobile drawer', async ({
  page,
}) => {
  const monitor = attachRuntimeMonitors(page)
  const viewports = [
    { width: 1440, height: 900 },
    { width: 1024, height: 768 },
    { width: 640, height: 800 },
    { width: 390, height: 844 },
  ]
  const tabTestIds = ['tab-profile', 'tab-branches', 'tab-isolation'] as const

  try {
    await signIn(page)
    await page.goto('/workspace')
    await expect(page.getByTestId('tab-profile')).toBeVisible()

    for (const theme of ['light', 'dark'] as const) {
      await setTheme(page, theme)
      for (const viewport of viewports) {
        await page.setViewportSize(viewport)
        const label = `${theme} ${viewport.width}x${viewport.height}`
        for (const tabTestId of tabTestIds) {
          await page.getByTestId(tabTestId).click()
          await waitForAnimations(page)
          await assertNoDomAnomalies(page, `${label} ${tabTestId}`)
        }

        await page.getByRole('button', { name: 'Arsipkan bisnis' }).click()
        const archiveDialog = page.getByRole('dialog')
        await expect(archiveDialog).toBeVisible()
        await waitForAnimations(page)
        await assertNoDomAnomalies(page, `${label} archive-dialog`)
        await page.keyboard.press('Escape')
        await expect(archiveDialog).toBeHidden()
        await waitForAnimations(page)

        await page.getByTestId('tab-profile').click()
        await waitForAnimations(page)

        if (viewport.width < 1024) {
          await page.getByRole('button', { name: 'Buka navigasi' }).click()
          const drawer = page.getByRole('dialog')
          await expect(drawer).toBeVisible()
          await waitForAnimations(page)
          await assertNoDomAnomalies(page, `${label} mobile-drawer`)
          await page.keyboard.press('Escape')
          await expect(drawer).toBeHidden()
          await waitForAnimations(page)
        }
      }
    }
  } finally {
    monitor.assertClean('workspace DOM anomaly scan')
  }
})
