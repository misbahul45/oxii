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

async function waitForPaint(page: Page): Promise<void> {
  await page.evaluate(
    () =>
      new Promise<void>((resolve) => {
        requestAnimationFrame(() => requestAnimationFrame(() => resolve()))
      }),
  )
}

async function setTheme(page: Page, theme: 'light' | 'dark'): Promise<string> {
  await page.evaluate((value) => {
    window.localStorage.setItem('theme', value)
  }, theme)
  await page.reload({ waitUntil: 'domcontentloaded' })
  await expect(page.locator('main h1')).toBeVisible()
  await waitForPaint(page)
  const isDark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
  expect(isDark, `expected theme ${theme}`).toBe(theme === 'dark')
  return page.evaluate(() => window.getComputedStyle(document.body).backgroundColor)
}

async function assertNoDomAnomalies(page: Page, context: string): Promise<void> {
  await waitForPaint(page)
  const report = await page.evaluate(() => {
    const issues: string[] = []
    const docOverflow = document.documentElement.scrollWidth - document.documentElement.clientWidth
    if (docOverflow > 1) {
      issues.push(`document horizontal overflow: ${docOverflow}px`)
    }

    const canvas = document.createElement('canvas')
    canvas.width = 1
    canvas.height = 1
    const ctx = canvas.getContext('2d')

    const toRgba = (color: string): [number, number, number, number] => {
      if (!ctx) return [0, 0, 0, 0]
      ctx.clearRect(0, 0, 1, 1)
      ctx.fillStyle = 'rgba(0, 0, 0, 0)'
      ctx.fillStyle = color
      ctx.fillRect(0, 0, 1, 1)
      const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data
      return [r ?? 0, g ?? 0, b ?? 0, (a ?? 0) / 255]
    }

    const blend = (
      fg: [number, number, number, number],
      bg: [number, number, number, number],
    ): [number, number, number, number] => {
      const a = fg[3]
      return [
        fg[0] * a + bg[0] * (1 - a),
        fg[1] * a + bg[1] * (1 - a),
        fg[2] * a + bg[2] * (1 - a),
        1,
      ]
    }

    const effectiveBg = (el: Element): [number, number, number, number] => {
      const layers: Array<[number, number, number, number]> = []
      let current: Element | null = el
      while (current) {
        const bg = toRgba(window.getComputedStyle(current).backgroundColor)
        if (bg[3] > 0) {
          layers.push(bg)
          if (bg[3] >= 0.99) break
        }
        current = current.parentElement
      }
      let resolved: [number, number, number, number] = [255, 255, 255, 1]
      for (let i = layers.length - 1; i >= 0; i -= 1) {
        const layer = layers[i]
        if (layer) resolved = blend(layer, resolved)
      }
      return resolved
    }

    const luminance = (rgb: [number, number, number, number]): number => {
      const channel = (v: number): number => {
        const s = v / 255
        return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
      }
      return 0.2126 * channel(rgb[0]) + 0.7152 * channel(rgb[1]) + 0.0722 * channel(rgb[2])
    }

    const contrastRatio = (
      fg: [number, number, number, number],
      bg: [number, number, number, number],
    ): number => {
      const blendedFg = blend(fg, bg)
      const l1 = luminance(blendedFg)
      const l2 = luminance(bg)
      return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)
    }

    const isVisible = (el: Element): boolean => {
      const style = window.getComputedStyle(el)
      if (
        style.display === 'none' ||
        style.visibility === 'hidden' ||
        Number(style.opacity) === 0
      ) {
        return false
      }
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
      const mainText = main instanceof HTMLElement ? main.innerText : (main.textContent ?? '')
      const forbiddenLeaks = [
        'optional_analytics',
        'optional_product_telemetry',
        'optional_marketing_insights',
        'optional_ai_processing',
        'optional_ai_training',
        'settings_security.revoked.v1',
        'privacy.ai_consent_revoked.v1',
        'settings_security.granted.v1',
        'VERSION_CONFLICT',
        'IDEMPOTENCY_CONFLICT',
        'local_test',
        'development',
      ]
      for (const leak of forbiddenLeaks) {
        if (mainText.includes(leak)) {
          issues.push(`raw backend token leaked in main text: ${leak}`)
        }
      }
      for (const control of main.querySelectorAll('button, a')) {
        if (!isVisible(control)) continue
        const rect = control.getBoundingClientRect()
        if (rect.width < 24 || rect.height < 24) {
          issues.push(
            `target size below 24px (${Math.round(rect.width)}x${Math.round(rect.height)}): "${control.textContent?.trim() || control.getAttribute('aria-label') || 'unnamed'}"`,
          )
        }
      }
    }

    const isDarkMode = document.documentElement.classList.contains('dark')
    if (!isDarkMode) {
      for (const el of document.querySelectorAll('body *')) {
        if (!isVisible(el)) continue
        const rawBg = window.getComputedStyle(el).backgroundColor
        const rgba = toRgba(rawBg)
        if (rgba[3] > 0 && rgba[0] === 255 && rgba[1] === 252 && rgba[2] === 200) {
          issues.push(
            `disallowed #fffcc8 background in light mode on <${el.tagName.toLowerCase()}> "${el.textContent?.trim().slice(0, 32)}"`,
          )
        }
      }
    }

    for (const surface of document.querySelectorAll(
      '[data-slot="card"], main section, main article, [role="dialog"], header, aside',
    )) {
      if (!isVisible(surface)) continue
      const style = window.getComputedStyle(surface)
      const backdrop = style.backdropFilter || style.getPropertyValue('-webkit-backdrop-filter')
      if (backdrop && backdrop.includes('blur(')) {
        issues.push(
          `disallowed backdrop-filter blur on <${surface.tagName.toLowerCase()}>: ${backdrop}`,
        )
      }
    }

    for (const nested of document.querySelectorAll('[data-slot="card"] [data-slot="card"]')) {
      if (!isVisible(nested)) continue
      issues.push('nested card detected: [data-slot="card"] [data-slot="card"]')
    }

    const dialog = document.querySelector('[role="dialog"]')
    if (dialog && isVisible(dialog)) {
      const dialogRect = dialog.getBoundingClientRect()
      if (dialogRect.left < -1 || dialogRect.right > window.innerWidth + 1) {
        issues.push(`dialog overflows viewport horizontally`)
      }
      if (dialog.scrollWidth > dialog.clientWidth + 1) {
        issues.push(`dialog has horizontal scrollbar`)
      }
      checkOverlaps(dialog, 'dialog')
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

    const contrastSelector =
      'main h1, main h2, [data-slot="badge"], main button, main a, [role="tab"], [role="dialog"] button, [role="dialog"] a, [data-testid^="consent-status-"], [data-testid="ai-gate-badge"], header nav a'
    for (const el of document.querySelectorAll(contrastSelector)) {
      if (!isVisible(el)) continue
      if (el instanceof HTMLButtonElement && el.disabled) continue
      const label = el.textContent?.trim()
      if (!label) continue
      const style = window.getComputedStyle(el)
      const fontSize = Number.parseFloat(style.fontSize)
      const fontWeight = Number.parseInt(style.fontWeight, 10)
      const isLargeText = fontSize >= 24 || (fontSize >= 18.66 && fontWeight >= 700)
      const threshold = isLargeText ? 3.0 : 4.5
      const fg = toRgba(style.color)
      const bg = effectiveBg(el)
      const ratio = contrastRatio(fg, bg)
      if (ratio < threshold) {
        issues.push(
          `low contrast ${ratio.toFixed(2)}:1 (min ${threshold}:1) on "${label.slice(0, 32)}"`,
        )
      }
    }

    return issues
  })

  expect(report, `DOM anomalies detected on ${context}`).toEqual([])
}

test('unauthenticated users are redirected to login for privacy and security routes', async ({
  page,
}) => {
  const monitors = attachRuntimeMonitors(page)
  try {
    for (const path of ['/settings/privacy', '/settings/consent/revoke', '/settings-security']) {
      await page.goto(path)
      await expect(page).toHaveURL(/\/login/)
    }
  } finally {
    monitors.assertClean('unauthenticated redirects')
  }
})

test('settings-security redirects authenticated user and settings hub links governance pages', async ({
  page,
}) => {
  const monitors = attachRuntimeMonitors(page)
  try {
    await signIn(page)
    await page.goto('/settings-security')
    await expect(page).toHaveURL(/\/settings\/privacy/)

    await page.goto('/settings')
    await expect(page.getByRole('heading', { name: 'Pengaturan', level: 1 })).toBeVisible()
    await expect(page.getByText('Lingkungan', { exact: true })).toBeVisible()
    await expect(page.getByText('Privasi & Persetujuan Data')).toBeVisible()
    await expect(page.getByRole('link', { name: /kelola persetujuan privasi/i })).toHaveAttribute(
      'href',
      '/settings/privacy',
    )
    await expect(page.getByRole('link', { name: /cabut izin ai/i })).toHaveAttribute(
      'href',
      '/settings/consent/revoke',
    )
    await expect(page.getByRole('heading', { name: 'Akun' })).toBeVisible()
    await expect(page.getByRole('link', { name: /keamanan akun/i })).toHaveAttribute(
      'href',
      '/account/security',
    )
    await expect(page.getByLabel('Berkas', { exact: true })).toBeAttached()
  } finally {
    monitors.assertClean('settings hub and redirect')
  }
})

test('live TASK-SEC-001 revoke, persistence, audit history lookup, and restore', async ({
  page,
}) => {
  const monitors = attachRuntimeMonitors(page)
  try {
    await signIn(page)
    await page.goto('/settings/privacy')
    await expect(
      page.getByRole('heading', { name: 'Privasi & Persetujuan Data', level: 1 }),
    ).toBeVisible()

    const row = page.getByTestId('consent-row-optional_analytics')
    await expect(row).toContainText('Analitik opsional')
    const statusBadge = page.getByTestId('consent-status-optional_analytics')
    const versionBadge = page.getByTestId('consent-version-optional_analytics')
    await expect(statusBadge).toBeVisible()

    if ((await statusBadge.textContent())?.trim() === 'Dicabut') {
      await row.getByRole('button', { name: 'Pulihkan izin', exact: true }).click()
      await page.getByRole('button', { name: 'Konfirmasi izin', exact: true }).click()
      await expect(statusBadge).toHaveText('Diizinkan')
    }

    const rawVersion = (await versionBadge.textContent())?.trim() ?? ''
    expect(rawVersion).toMatch(/^v\d+$/)
    const versionBefore = Number.parseInt(rawVersion.slice(1), 10)
    const reasonNote = `e2e-sec-001-${Date.now()}`

    try {
      await row.getByRole('button', { name: 'Cabut izin', exact: true }).click()
      await page.getByLabel('Alasan (opsional)').fill(reasonNote)
      await page.getByRole('button', { name: 'Konfirmasi pencabutan', exact: true }).click()

      await expect(statusBadge).toHaveText('Dicabut')
      await expect(versionBadge).toHaveText(`v${versionBefore + 1}`)

      await page.reload()
      await expect(page.getByTestId('consent-status-optional_analytics')).toHaveText('Dicabut')
      await expect(page.getByTestId('consent-version-optional_analytics')).toHaveText(
        `v${versionBefore + 1}`,
      )

      await page.getByRole('tab', { name: /riwayat audit/i }).click()
      const entry = page
        .getByTestId('consent-history-entry')
        .filter({ hasText: reasonNote })
        .filter({ hasText: 'Pencabutan izin opsional' })
        .first()
      await expect(entry).toBeVisible()

      const correlationId = (await entry.getAttribute('data-correlation-id')) ?? ''
      expect(correlationId.length).toBeGreaterThanOrEqual(8)

      await page.getByLabel('ID permintaan', { exact: true }).fill(correlationId)
      await page.getByRole('button', { name: /periksa id/i }).click()
      await expect(page.getByText('Catatan ditemukan')).toBeVisible()
    } finally {
      await page.goto('/settings/privacy')
      const restoreBadge = page.getByTestId('consent-status-optional_analytics')
      if (await restoreBadge.isVisible()) {
        const currentStatus = (await restoreBadge.textContent())?.trim()
        if (currentStatus === 'Dicabut') {
          await page
            .getByTestId('consent-row-optional_analytics')
            .getByRole('button', { name: 'Pulihkan izin', exact: true })
            .click()
          await page.getByRole('button', { name: 'Konfirmasi izin', exact: true }).click()
          await expect(restoreBadge).toHaveText('Diizinkan')
        }
      }
    }
  } finally {
    monitors.assertClean('TASK-SEC-001 flow')
  }
})

test('live TASK-SEC-002 AI consent revoke, gate check, history verification, and restore', async ({
  page,
}) => {
  const monitors = attachRuntimeMonitors(page)
  try {
    await signIn(page)
    await page.goto('/settings/consent/revoke')

    const badge = page.getByTestId('ai-gate-badge')
    await expect(badge).toBeVisible()
    if ((await badge.textContent())?.trim() === 'Diblokir (Dicabut)') {
      await page.getByRole('button', { name: 'Pulihkan izin AI', exact: true }).click()
      await expect(badge).toHaveText('Diizinkan')
    }

    const aiReason = `e2e-sec-002-${Date.now()}`
    try {
      await page.getByLabel('Alasan (opsional)').fill(aiReason)
      await page.getByRole('button', { name: 'Cabut izin AI', exact: true }).click()

      const receipt = page.getByTestId('ai-consent-receipt')
      await expect(receipt).toBeVisible()
      await expect(receipt).toContainText('Pencabutan izin pemrosesan AI')
      const correlationLine = page.getByTestId('ai-receipt-correlation-id')
      const aiCorrelationId = (await correlationLine.getAttribute('data-correlation-id')) ?? ''
      expect(aiCorrelationId.length).toBeGreaterThanOrEqual(8)
      await expect(badge).toHaveText('Diblokir (Dicabut)')

      await page.reload()
      await expect(page.getByTestId('ai-gate-badge')).toHaveText('Diblokir (Dicabut)')

      await page.goto('/settings/privacy')
      const aiGateKpi = page.getByTestId('ai-gate-kpi')
      await expect(aiGateKpi).toContainText('Diblokir')

      await page.getByRole('tab', { name: /riwayat audit/i }).click()
      const historyEntry = page.locator(
        `[data-testid="consent-history-entry"][data-correlation-id="${aiCorrelationId}"]`,
      )
      await expect(historyEntry).toBeVisible()
      await expect(historyEntry).toContainText(aiReason)
      await expect(historyEntry).toContainText('Pencabutan izin pemrosesan AI')

      await page.getByLabel('ID permintaan', { exact: true }).fill(aiCorrelationId)
      await page.getByRole('button', { name: /periksa id/i }).click()
      await expect(page.getByText('Catatan ditemukan')).toBeVisible()
    } finally {
      await page.goto('/settings/consent/revoke')
      const restoreBadge = page.getByTestId('ai-gate-badge')
      if (await restoreBadge.isVisible()) {
        if ((await restoreBadge.textContent())?.trim() === 'Diblokir (Dicabut)') {
          await page.getByRole('button', { name: 'Pulihkan izin AI', exact: true }).click()
          await expect(restoreBadge).toHaveText('Diizinkan')
        }
      }
    }
  } finally {
    monitors.assertClean('TASK-SEC-002 flow')
  }
})

test('settings and FG-36 pages have zero DOM anomalies across viewports, themes, sheet, and dialog', async ({
  page,
}) => {
  test.setTimeout(90_000)
  const monitors = attachRuntimeMonitors(page)
  try {
    await signIn(page)

    const viewports = [
      { width: 1440, height: 900 },
      { width: 1024, height: 768 },
      { width: 640, height: 800 },
      { width: 390, height: 844 },
    ] as const

    const pageBackgrounds: Record<string, { light?: string; dark?: string }> = {}

    for (const theme of ['light', 'dark'] as const) {
      for (const path of ['/settings', '/settings/privacy', '/settings/consent/revoke'] as const) {
        await page.goto(path, { waitUntil: 'domcontentloaded' })
        await expect(page.locator('main h1')).toBeVisible()
        const bg = await setTheme(page, theme)
        if (path === '/settings') {
          await expect(page.getByRole('link', { name: /keamanan akun/i })).toBeVisible()
        } else if (path === '/settings/privacy') {
          await expect(page.getByTestId('consent-row-optional_analytics')).toBeVisible()
        } else {
          await expect(page.getByTestId('ai-gate-badge')).toBeVisible()
        }
        pageBackgrounds[path] = { ...pageBackgrounds[path], [theme]: bg }

        for (const viewport of viewports) {
          await page.setViewportSize(viewport)
          await assertNoDomAnomalies(page, `${path} ${theme} ${viewport.width}x${viewport.height}`)

          if (viewport.width === 390 || viewport.width === 640) {
            await page.getByRole('button', { name: 'Buka navigasi' }).click()
            const sheet = page.getByRole('dialog')
            await expect(sheet).toBeVisible()
            await sheet.evaluate(async (el) => {
              await Promise.allSettled(el.getAnimations().map((anim) => anim.finished))
            })
            await assertNoDomAnomalies(
              page,
              `${path} mobile-sheet ${theme} ${viewport.width}x${viewport.height}`,
            )
            await page.keyboard.press('Escape')
            await expect(sheet).toBeHidden()
          }

          if (path === '/settings/privacy') {
            await page.getByRole('tab', { name: /riwayat audit/i }).click()
            await expect(page.getByLabel('ID permintaan', { exact: true })).toBeVisible()
            await assertNoDomAnomalies(
              page,
              `${path} history ${theme} ${viewport.width}x${viewport.height}`,
            )
            await page.getByRole('tab', { name: /kontrol izin/i }).click()
            await expect(page.getByTestId('consent-row-optional_analytics')).toBeVisible()
          }
        }

        if (path === '/settings/privacy') {
          await page.setViewportSize({ width: 1440, height: 900 })
          const row = page.getByTestId('consent-row-optional_analytics')
          const status = page.getByTestId('consent-status-optional_analytics')
          await expect(status).toBeVisible()
          if ((await status.textContent())?.trim() === 'Diizinkan') {
            await row.getByRole('button', { name: 'Cabut izin', exact: true }).click()
            await expect(page.getByRole('dialog')).toBeVisible()
            await assertNoDomAnomalies(page, `/settings/privacy dialog ${theme} 1440x900`)
            await page.getByRole('button', { name: 'Batal', exact: true }).click()
            await expect(page.getByRole('dialog')).toBeHidden()
          }
        }
      }
    }

    for (const path of ['/settings', '/settings/privacy', '/settings/consent/revoke'] as const) {
      const pair = pageBackgrounds[path]
      expect(pair?.light, `light background captured on ${path}`).toBeTruthy()
      expect(pair?.dark, `dark background captured on ${path}`).toBeTruthy()
      expect(pair?.light, `theme background must differ on ${path}`).not.toBe(pair?.dark)
    }
  } finally {
    monitors.assertClean('settings and FG-36 matrix')
  }
})
