import { expect, test, type Page } from '@playwright/test'

const motionLogo = (page: Page) => page.locator('[data-shared-logo]')
const primaryNav = (page: Page) => page.getByRole('navigation', { name: 'Primary', exact: true })

async function openLanding(page: Page) {
  await page.goto('/')
  await expect(page.locator('[data-landing]')).toHaveAttribute('data-cinematic', '')
}

async function scrollLogo(page: Page, progress: number) {
  await page.locator('[data-hero]').evaluate((hero, position) => {
    window.scrollTo({ top: Math.ceil(hero.clientHeight * 0.64 * position), behavior: 'instant' })
  }, progress)
  await page.evaluate(async () => {
    await new Promise<void>((resolve) =>
      requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
    )
  })
}

async function logoBox(page: Page) {
  const box = await motionLogo(page).boundingBox()
  if (!box) throw new Error('The shared logo is outside the page')
  return box
}

async function expectAligned(page: Page, anchorSelector: string) {
  const anchor = await page.locator(anchorSelector).boundingBox()
  if (!anchor) throw new Error(`Missing logo anchor ${anchorSelector}`)
  await expect
    .poll(async () => {
      const logo = await logoBox(page)
      return Math.max(
        Math.abs(logo.x - anchor.x),
        Math.abs(logo.y - anchor.y),
        Math.abs(logo.width - anchor.width),
        Math.abs(logo.height - anchor.height),
      )
    })
    .toBeLessThan(2)
}

test('opens on a single centered original wordmark and usable public links', async ({ page }) => {
  await openLanding(page)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(
    'Your business. Operating smarter.',
  )
  await expect(page.getByRole('img', { name: 'OXII', exact: true })).toHaveCount(1)
  await expect(page.getByRole('link', { name: 'Get started' }).first()).toHaveAttribute(
    'href',
    '/login',
  )
  await expect(page.getByRole('link', { name: 'Explore OXII' })).toHaveAttribute('href', '#product')
  await expect(primaryNav(page)).toHaveCount(0)
  await expect(page.locator('[data-landing-header]')).toHaveCSS('opacity', '0')
  await expectAligned(page, '[data-logo-source]')
  const logo = await logoBox(page)
  expect(logo.width).toBeGreaterThan(480)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    page.viewportSize()?.width,
  )
})

test('traverses the same scale and position in both directions', async ({ page }) => {
  await openLanding(page)
  await expectAligned(page, '[data-logo-source]')
  const samples = new Map<number, Awaited<ReturnType<typeof logoBox>>>()
  for (const point of [0, 0.25, 0.5, 0.75, 1]) {
    await scrollLogo(page, point)
    samples.set(point, await logoBox(page))
    if (point === 0.5) {
      const opacity = await page
        .locator('[data-hero-copy]')
        .evaluate((copy) => Number(getComputedStyle(copy).opacity))
      expect(opacity).toBeLessThan(0.05)
    }
  }

  await expectAligned(page, '[data-logo-target]')
  await expect(primaryNav(page)).toBeVisible()
  await expect(page.locator('[data-landing-header]')).toHaveCSS('opacity', '1')
  let previousWidth = 0
  for (const point of [1, 0.75, 0.5, 0.25, 0]) {
    await scrollLogo(page, point)
    const current = await logoBox(page)
    const forward = samples.get(point)!
    expect(Math.abs(current.width - forward.width)).toBeLessThan(2)
    expect(Math.abs(current.x - forward.x)).toBeLessThan(2)
    expect(Math.abs(current.y - forward.y)).toBeLessThan(2)
    expect(current.width).toBeGreaterThan(previousWidth)
    previousWidth = current.width
  }

  await expectAligned(page, '[data-logo-source]')
  await expect(primaryNav(page)).toHaveCount(0)
  await expect(page.locator('[data-landing-header]')).toHaveCSS('opacity', '0')
})

test('interrupts repeated reversals and restores mid-scroll and docked after reload', async ({
  page,
}) => {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  await openLanding(page)
  for (const position of [0.48, 0.7, 0.36, 0.6, 0.36, 1, 0, 1, 0]) {
    await scrollLogo(page, position)
    await expect(motionLogo(page)).toHaveCount(1)
  }
  await expectAligned(page, '[data-logo-source]')
  for (const point of [0, 0.5, 1.2]) {
    await scrollLogo(page, point)
    const before = await logoBox(page)
    await page.reload()
    await expect(page.locator('[data-landing]')).toHaveAttribute('data-cinematic', '')
    await expect
      .poll(async () => Math.abs((await logoBox(page)).width - before.width))
      .toBeLessThan(2)
  }
  await expectAligned(page, '[data-logo-target]')
  expect(errors).toEqual([])
})

test('remeasures on resize and offers a keyboard-operated mobile menu', async ({ page }) => {
  await openLanding(page)
  await page.setViewportSize({ width: 768, height: 960 })
  await expectAligned(page, '[data-logo-source]')
  await scrollLogo(page, 0.5)
  await page.setViewportSize({ width: 390, height: 844 })
  await scrollLogo(page, 0.5)
  const mobileMiddle = await logoBox(page)
  expect(mobileMiddle.width).toBeGreaterThan(110)
  expect(mobileMiddle.width).toBeLessThan(320)
  await scrollLogo(page, 1)
  await expectAligned(page, '[data-logo-target]')

  const trigger = page.getByRole('button', { name: 'Open navigation' })
  await trigger.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('dialog', { name: 'Explore OXII' })).toBeVisible()
  await expect(page.locator('[data-slot=sheet-title]')).toHaveCSS(
    'font-family',
    /geist(?![\s_-]*mono)/i,
  )
  await page.keyboard.press('Escape')
  await expect(trigger).toBeFocused()
  await trigger.click()
  await page.getByRole('dialog').getByRole('link', { name: 'How it works' }).click()
  await expect(page).toHaveURL(/#workflow$/)
  await expect(page.getByRole('dialog')).toHaveCount(0)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)

  await scrollLogo(page, 0)
  await expectAligned(page, '[data-logo-source]')
  await expect(primaryNav(page)).toHaveCount(0)
  await page.setViewportSize({ width: 360, height: 780 })
  await expectAligned(page, '[data-logo-source]')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
})

test('supports reduced motion and reinitializes on return from sign in', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await expect(primaryNav(page)).toBeVisible()
  await expect(page.locator('[data-landing]')).not.toHaveAttribute('data-cinematic', '')
  await expectAligned(page, '[data-logo-source]')
  await scrollLogo(page, 0.65)
  await expect(primaryNav(page)).toBeVisible()
  await expectAligned(page, '[data-logo-source]')

  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(page.locator('[data-landing]')).toHaveAttribute('data-cinematic', '')
  await scrollLogo(page, 1)
  await primaryNav(page).getByRole('link', { name: 'Sign in', exact: true }).click()
  await expect(page).toHaveURL(/\/login$/)
  await page.goBack()
  await expect(page.locator('[data-landing]')).toHaveAttribute('data-cinematic', '')
  await scrollLogo(page, 0)
  await expectAligned(page, '[data-logo-source]')
})

test('leaves readable content and working links without JavaScript', async ({
  browser,
  baseURL,
}) => {
  const context = await browser.newContext({ baseURL, javaScriptEnabled: false })
  try {
    const page = await context.newPage()
    await page.goto('/')
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.getByRole('img', { name: 'OXII', exact: true })).toBeVisible()
    await expect(primaryNav(page)).toBeVisible()
    await page.getByRole('link', { name: 'Explore OXII' }).click()
    await expect(page).toHaveURL(/#product$/)
  } finally {
    await context.close()
  }
})
