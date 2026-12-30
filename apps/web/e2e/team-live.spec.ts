import { randomUUID } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { expect, test, type Page } from '@playwright/test'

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

async function signIn(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Email').fill(credential('OXII_DEMO_EMAIL'))
  await page.getByLabel('Sandi', { exact: true }).fill(credential('OXII_DEMO_PASSWORD'))
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 })
}

async function assertNoDomAnomalies(page: Page, label: string): Promise<void> {
  const anomalies = await page.evaluate((checkLabel) => {
    const issues: string[] = []
    const isVisible = (el: Element): boolean => {
      const rect = el.getBoundingClientRect()
      if (rect.width === 0 || rect.height === 0) return false
      const style = getComputedStyle(el)
      return style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0'
    }

    if (document.documentElement.scrollWidth > document.documentElement.clientWidth + 1) {
      issues.push(
        `${checkLabel}: document horizontal overflow ${document.documentElement.scrollWidth} > ${document.documentElement.clientWidth}`,
      )
    }

    const tablists = Array.from(document.querySelectorAll('[role="tablist"]'))
    for (const tablist of tablists) {
      if (!isVisible(tablist)) continue
      const style = getComputedStyle(tablist)
      if (
        style.overflowY === 'auto' ||
        style.overflowY === 'scroll' ||
        style.overflowX === 'auto' ||
        style.overflowX === 'scroll'
      ) {
        issues.push(
          `${checkLabel}: tablist has scrollable overflow (${style.overflowX}/${style.overflowY})`,
        )
      }
      if (tablist.scrollHeight > tablist.clientHeight + 1) {
        issues.push(
          `${checkLabel}: tablist vertical overflow ${tablist.scrollHeight} > ${tablist.clientHeight}`,
        )
      }
      if (tablist.scrollWidth > tablist.clientWidth + 1) {
        issues.push(
          `${checkLabel}: tablist horizontal overflow ${tablist.scrollWidth} > ${tablist.clientWidth}`,
        )
      }
    }

    const targets = Array.from(
      document.querySelectorAll(
        'body > div, header, header *, main, main *, [role="tablist"], [role="tab"], button, a, [data-slot="card"], [data-slot="alert"], [data-slot="badge"]',
      ),
    )
    const seen = new Set<Element>()
    for (const el of targets) {
      if (seen.has(el) || !isVisible(el)) continue
      seen.add(el)
      const tag = el.tagName.toLowerCase()
      const slot = el.getAttribute('data-slot') ?? ''
      if (tag === 'pre' && el.closest('details')) continue
      if (slot === 'table-container') continue
      if (tag === 'input' || tag === 'textarea' || tag === 'select') continue
      const style = getComputedStyle(el)
      const isOuterScroll = el.matches('body > div') && el.classList.contains('h-svh')
      const scrollsY =
        !isOuterScroll &&
        (style.overflowY === 'auto' || style.overflowY === 'scroll') &&
        el.scrollHeight > el.clientHeight + 1
      const scrollsX =
        (style.overflowX === 'auto' || style.overflowX === 'scroll') &&
        el.scrollWidth > el.clientWidth + 1
      if (scrollsY || scrollsX) {
        issues.push(
          `${checkLabel}: unintended scrollbar on <${tag}${slot ? ` data-slot="${slot}"` : ''}> (${el.textContent?.trim().slice(0, 40) ?? ''})`,
        )
      }
      if (
        (tag === 'button' ||
          tag === 'a' ||
          el.getAttribute('role') === 'tab' ||
          slot === 'badge') &&
        slot !== 'switch' &&
        !el.classList.contains('truncate') &&
        (el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 2)
      ) {
        issues.push(
          `${checkLabel}: clipped <${tag}${slot ? ` data-slot="${slot}"` : ''}> (${el.textContent?.trim().slice(0, 40) ?? ''}) w:${el.scrollWidth}>${el.clientWidth} h:${el.scrollHeight}>${el.clientHeight}`,
        )
      }
    }

    const header = document.querySelector('header')
    if (header && isVisible(header)) {
      const logo = header.querySelector('a[aria-label="OXII dashboard"]')
      const nav = header.querySelector('nav[aria-label="Primary navigation"]')
      const actions = header.querySelector('.col-start-3')
      if (logo && nav && actions && isVisible(logo) && isVisible(nav) && isVisible(actions)) {
        const logoRect = logo.getBoundingClientRect()
        const navRect = nav.getBoundingClientRect()
        const actionsRect = actions.getBoundingClientRect()
        if (logoRect.right + 8 > navRect.left) {
          issues.push(
            `${checkLabel}: TeamNav logo overlaps nav (${Math.round(logoRect.right)} vs ${Math.round(navRect.left)})`,
          )
        }
        if (navRect.right + 8 > actionsRect.left) {
          issues.push(
            `${checkLabel}: TeamNav nav overlaps actions (${Math.round(navRect.right)} vs ${Math.round(actionsRect.left)})`,
          )
        }
      }
    }

    return issues
  }, label)

  expect(anomalies, `DOM anomalies detected at ${label}`).toEqual([])
}

test('live average user navigates navbar, keeps multiple invite tokens, revokes, and checks activity', async ({
  page,
}) => {
  await signIn(page)

  const stamp = Date.now()
  const emailA = `qa-live-a-${stamp}@example.test`
  const emailB = `qa-live-b-${stamp}@example.test`

  await page.goto('/team')
  await expect(page).toHaveURL(/\/team$/)
  const nav = page.getByRole('navigation', { name: 'Primary navigation' })
  await expect(nav.getByRole('link', { name: 'Team' })).toHaveAttribute('aria-current', 'page')
  await expect(nav.getByRole('link', { name: 'Dashboard' })).toBeVisible()
  await expect(nav.getByRole('link', { name: 'Knowledge' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Team & Permissions' })).toBeVisible()

  await page.getByLabel('Member email').fill(emailA)
  await page.getByRole('button', { name: 'Create invitation' }).click()
  const tray = page.getByRole('region', { name: 'Issued one-time invitation links' })
  await expect(tray.getByText(emailA)).toBeVisible({ timeout: 15000 })

  await page.getByLabel('Member email').fill(emailB)
  await page.getByRole('button', { name: 'Create invitation' }).click()
  await expect(tray.getByText(emailB)).toBeVisible({ timeout: 15000 })
  await expect(tray.getByText(emailA)).toBeVisible()
  await expect(tray.locator('li')).toHaveCount(2)
  await assertNoDomAnomalies(page, 'team-with-2-tokens-1440')

  await page.getByRole('tab', { name: 'Invitations' }).click()
  const table = page.getByRole('tabpanel').getByRole('table')
  await expect(table.getByText(emailA)).toBeVisible({ timeout: 15000 })
  await expect(table.getByText(emailB)).toBeVisible()
  await expect(table.getByText('Pending').first()).toBeVisible()
  await expect(page.getByText('Tertunda')).toHaveCount(0)

  for (const targetEmail of [emailA, emailB]) {
    const row = table.locator('tr', { hasText: targetEmail })
    await row.getByRole('button', { name: 'Revoke' }).click()
    await page.getByRole('alertdialog').getByRole('button', { name: 'Revoke invitation' }).click()
    await expect(row.getByText('Revoked')).toBeVisible({ timeout: 15000 })
  }
  await expect(page.getByRole('region', { name: 'Issued one-time invitation links' })).toHaveCount(
    0,
  )

  await page.getByRole('tab', { name: 'Activity' }).click()
  await expect(page.getByRole('tabpanel').getByText(`Invited ${emailB} as Staff.`)).toBeVisible({
    timeout: 15000,
  })

  await nav.getByRole('link', { name: 'Dashboard' }).click()
  await expect(page).toHaveURL(/\/dashboard/)
})

test('live nitpicky techie verifies layout stability, target sizes, zero anomalies, and zero console errors', async ({
  page,
}) => {
  const consoleErrors: string[] = []
  const pageErrors: string[] = []
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text())
  })
  page.on('pageerror', (err) => pageErrors.push(err.message))

  await page.setViewportSize({ width: 1440, height: 900 })
  await signIn(page)
  await page.goto('/team')
  await expect(page.getByRole('heading', { name: 'Team & Permissions' })).toBeVisible()

  await page.evaluate(() => {
    const win = window as unknown as { __cls?: number }
    win.__cls = 0
    const observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        const shift = entry as PerformanceEntry & { value?: number; hadRecentInput?: boolean }
        if (!shift.hadRecentInput) {
          win.__cls = (win.__cls ?? 0) + (shift.value ?? 0)
        }
      }
    })
    observer.observe({ type: 'layout-shift', buffered: true })
  })

  const heading = page.getByRole('heading', { name: 'Team & Permissions' })
  const baseBox = await heading.boundingBox()
  expect(baseBox).not.toBeNull()

  const alignment = await page.evaluate(() => {
    const logo = document.querySelector('header a[aria-label="OXII dashboard"]')
    const h1 = document.querySelector('h1')
    const signOut = document.querySelector('header button[aria-label="Sign out"]')
    const firstCard = document.querySelector('main [data-slot="card"]')
    const submitBtn = document.querySelector('form button[type="submit"]')
    const emailInput = document.querySelector('#team-invite-email')
    return {
      logoLeftDelta: Math.abs(
        (logo?.getBoundingClientRect().left ?? 0) - (h1?.getBoundingClientRect().left ?? 0),
      ),
      rightEdgeDelta: Math.abs(
        (signOut?.getBoundingClientRect().right ?? 0) -
          (firstCard?.getBoundingClientRect().right ?? 0),
      ),
      submitHeightDelta: Math.abs(
        (submitBtn?.getBoundingClientRect().height ?? 0) -
          (emailInput?.getBoundingClientRect().height ?? 0),
      ),
    }
  })
  expect(alignment.logoLeftDelta).toBeLessThanOrEqual(1)
  expect(alignment.rightEdgeDelta).toBeLessThanOrEqual(1)
  expect(alignment.submitHeightDelta).toBeLessThanOrEqual(1)

  for (const tabName of ['Invitations', 'Role permissions', 'Activity', 'Members']) {
    const tab = page.getByRole('tab', { name: tabName })
    await tab.click()
    await expect(tab).toHaveAttribute('aria-selected', 'true')
    await page.waitForTimeout(150)
    const currentBox = await heading.boundingBox()
    expect(Math.abs((currentBox?.x ?? 0) - (baseBox?.x ?? 0))).toBeLessThanOrEqual(1)
    expect(Math.abs((currentBox?.y ?? 0) - (baseBox?.y ?? 0))).toBeLessThanOrEqual(1)
    await assertNoDomAnomalies(page, `team-${tabName}-1440`)
  }

  for (const viewport of [
    { width: 1024, height: 768, label: 'team-1024' },
    { width: 640, height: 844, label: 'team-640' },
    { width: 390, height: 844, label: 'team-390' },
  ]) {
    await page.setViewportSize({ width: viewport.width, height: viewport.height })
    for (const tabName of ['Members', 'Invitations', 'Role permissions', 'Activity']) {
      await page.getByRole('tab', { name: tabName }).click()
      await page.waitForTimeout(120)
      await assertNoDomAnomalies(page, `${viewport.label}-${tabName}`)
    }
  }

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.waitForTimeout(150)

  const smallTargets = await page.evaluate(() => {
    const items = Array.from(document.querySelectorAll('header a, header button, [role="tab"]'))
    return items
      .map((el) => {
        const rect = el.getBoundingClientRect()
        return { text: el.textContent?.trim() ?? '', w: rect.width, h: rect.height }
      })
      .filter((item) => item.w > 0 && item.h > 0 && (item.w < 24 || item.h < 24))
  })
  expect(smallTargets).toEqual([])

  const clsTeam = await page.evaluate(() => (window as unknown as { __cls?: number }).__cls ?? 0)
  expect(clsTeam).toBeLessThan(0.05)

  expect(pageErrors).toEqual([])
  expect(consoleErrors).toEqual([])

  await page.goto('/team/members/remove')
  await expect(page.getByRole('heading', { name: 'Remove member' })).toBeVisible()
  await page.getByRole('button', { name: /demo@oxii\.local/i }).click()
  await expect(page.getByText('Owner permission required')).toBeVisible()
  await assertNoDomAnomalies(page, 'member-remove-selected-1440')
  expect(consoleErrors).toEqual([])
  expect(pageErrors).toEqual([])

  await page.goto('/team/invitations')
  const card = page.locator('[data-slot="card"]').first()
  const cardBefore = await card.boundingBox()
  await page.getByLabel('One-time token').fill('invalid-short-token-value-12345')
  await page.getByRole('button', { name: 'Accept invitation' }).click()
  await expect(page.locator('[data-slot="alert"]')).toBeVisible({ timeout: 15000 })
  const cardAfter = await card.boundingBox()
  expect(Math.abs((cardAfter?.y ?? 0) - (cardBefore?.y ?? 0))).toBeLessThanOrEqual(1)
  await assertNoDomAnomalies(page, 'invite-respond-error-1440')

  expect(pageErrors).toEqual([])
})

test('live adversarial hacker enforces auth boundaries, storage hygiene, and hostile payloads', async ({
  page,
  request,
}) => {
  const anonApi = await request.get('/bff/team/members')
  expect(anonApi.status()).toBe(401)

  await page.goto('/team')
  await expect(page).toHaveURL(/\/login/)

  await signIn(page)
  await page.goto('/team')
  await expect(page.getByRole('heading', { name: 'Team & Permissions' })).toBeVisible()

  const storageDump = await page.evaluate(() => ({
    local: JSON.stringify(localStorage),
    session: JSON.stringify(sessionStorage),
  }))
  expect(storageDump.local).toBe('{}')
  expect(storageDump.session).toBe('{}')

  const postInviteEmail = `qa-sec-${Date.now()}@example.test`
  await page.getByLabel('Member email').fill(postInviteEmail)
  await page.getByRole('button', { name: 'Create invitation' }).click()
  const secTray = page.getByRole('region', { name: 'Issued one-time invitation links' })
  await expect(secTray.getByText(postInviteEmail)).toBeVisible({ timeout: 15000 })
  const postInviteStorage = await page.evaluate(() => ({
    local: JSON.stringify(localStorage),
    session: JSON.stringify(sessionStorage),
  }))
  expect(postInviteStorage.local).toBe('{}')
  expect(postInviteStorage.session).toBe('{}')
  await page.getByRole('tab', { name: 'Invitations' }).click()
  const secRow = page.getByRole('tabpanel').getByRole('table').locator('tr', {
    hasText: postInviteEmail,
  })
  await secRow.getByRole('button', { name: 'Revoke' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Revoke invitation' }).click()
  await expect(secRow.getByText('Revoked')).toBeVisible({ timeout: 15000 })

  const ownerEscalation = await page.evaluate(async (idemKey) => {
    const res = await fetch('/bff/team/requests', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'idempotency-key': idemKey },
      body: JSON.stringify({ email: 'hacker@example.test', role: 'owner' }),
    })
    return res.status
  }, randomUUID())
  expect([400, 422]).toContain(ownerEscalation)

  const injectedPermissions = await page.evaluate(async (idemKey) => {
    const res = await fetch('/bff/team/requests', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'idempotency-key': idemKey },
      body: JSON.stringify({
        email: 'hacker@example.test',
        role: 'staff',
        permissions: ['team:manage_permissions'],
      }),
    })
    return res.status
  }, randomUUID())
  expect([400, 422]).toContain(injectedPermissions)

  const missingIdemKey = await page.evaluate(async () => {
    const res = await fetch('/bff/team/requests', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email: 'hacker@example.test', role: 'staff' }),
    })
    return res.status
  })
  expect([400, 422]).toContain(missingIdemKey)

  const xssAttempt = '<img src=x onerror=alert(1)>@example.test'
  await page.getByLabel('Member email').fill(xssAttempt)
  await page.getByRole('button', { name: 'Create invitation' }).click()
  await expect(page.locator('[data-slot="alert"]')).toContainText(/valid email/i)
  await expect(page.getByLabel('Member email')).toHaveAttribute('aria-invalid', 'true')
  await expect(page.getByLabel('Expires in (hours)')).toHaveAttribute('aria-invalid', 'false')
  await assertNoDomAnomalies(page, 'team-validation-error-1440')
})
