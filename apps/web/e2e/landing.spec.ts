import { expect, test, type Locator, type Page } from '@playwright/test'

const header = (page: Page) => page.locator('[data-oxii-header]')
const headerShell = (page: Page) => header(page).locator('div').first()
const headerSurface = (page: Page) => headerShell(page).locator('div').first()
const primaryNav = (page: Page) => page.getByRole('navigation', { name: 'Main navigation' })
const brandImage = (page: Page) => header(page).getByRole('img', { name: 'OXII', exact: true })

async function openLanding(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
}

async function boxOf(locator: Locator) {
  const box = await locator.boundingBox()
  if (!box) throw new Error('The element is outside the page')
  return box
}

async function sectionTop(page: Page, id: string) {
  const box = await page.locator(`#${id}`).boundingBox()
  if (!box) throw new Error(`The #${id} section is outside the page`)
  return box.y
}

test('anonymous retries keep private data and session cookies out of the landing response', async ({
  request,
}) => {
  const headers = { 'Idempotency-Key': crypto.randomUUID() }
  for (let attempt = 0; attempt < 2; attempt++) {
    const response = await request.get('/', { headers, maxRedirects: 0 })
    expect(response.status()).toBe(200)
    expect(response.headers()['set-cookie'] ?? '').not.toContain('oxii_session=')
    const html = await response.text()
    expect(html).toContain('href="/authentication"')
    expect(html).not.toMatch(/account_id|owner_user_id|business_id|tenant_id|oxii_session/)
    expect(html).not.toMatch(/href="\/(dashboard|settings)\b/)
  }
})

test('menampilkan hero publik, merek, dan tautan yang benar', async ({ page }) => {
  await openLanding(page)

  await expect(page.getByRole('heading', { level: 1 })).toHaveText(
    /your business\.\s*operating smarter\./i,
  )
  await expect(page.getByRole('link', { name: 'Get started' }).first()).toHaveAttribute(
    'href',
    '/authentication',
  )
  await expect(page.getByRole('link', { name: 'Sign in' }).first()).toHaveAttribute(
    'href',
    '/login',
  )
  await expect(page.getByRole('link', { name: 'Explore OXII' })).toHaveAttribute('href', '#product')

  await expect(brandImage(page)).toBeVisible()
  expect((await boxOf(brandImage(page))).width).toBeGreaterThan(80)
  await expect(primaryNav(page)).toBeVisible()
  await expect(primaryNav(page).getByRole('link')).toHaveCount(5)

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth)
  const viewport = await page.evaluate(() => document.documentElement.clientWidth)
  expect(overflow).toBe(viewport)
})

test('menggulir ke seksi yang dituju dari navigasi utama', async ({ page }) => {
  await openLanding(page)

  await primaryNav(page).getByRole('link', { name: 'Product' }).click()

  await expect(page).toHaveURL(/#product$/)
  await expect.poll(() => sectionTop(page, 'product')).toBeLessThan(200)
  await expect.poll(() => sectionTop(page, 'product')).toBeGreaterThan(-40)
})

test('memunculkan seksi yang belum terlihat saat digulir', async ({ page }) => {
  await openLanding(page)

  const firstSection = page.locator('[data-reveal]').first()
  await expect(firstSection).toHaveCSS('opacity', '0')

  await page.locator('[data-reveal]').nth(1).scrollIntoViewIfNeeded()

  await expect.poll(() => firstSection.evaluate((node) => getComputedStyle(node).opacity)).toBe('1')
  await expect
    .poll(() =>
      page
        .locator('[data-reveal]')
        .nth(1)
        .evaluate((node) => getComputedStyle(node).opacity),
    )
    .toBe('1')
})

test('mengubah header menjadi permukaan mengambang saat digulir', async ({ page }) => {
  await openLanding(page)

  const headerBox = await boxOf(header(page))
  const restingBox = await boxOf(headerSurface(page))
  expect(Math.abs(restingBox.width - headerBox.width)).toBeLessThan(2)

  await page.evaluate(() => window.scrollTo({ top: 600, behavior: 'instant' }))

  await expect
    .poll(async () => (await boxOf(headerSurface(page))).width)
    .toBeLessThan(headerBox.width - 100)
  await expect.poll(() => boxOf(headerShell(page)).then((box) => box.y)).toBeGreaterThan(8)
  await expect.poll(() => boxOf(headerSurface(page)).then((box) => box.x)).toBeGreaterThan(40)
})

test('mengoperasikan menu navigasi mobile dengan keyboard', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await openLanding(page)

  const trigger = page.getByRole('button', { name: 'Open navigation' })
  await trigger.focus()
  await page.keyboard.press('Enter')

  const dialog = page.getByRole('dialog')
  await expect(dialog).toBeVisible()
  await expect(page.locator('[data-slot=sheet-title]')).toHaveCSS(
    'font-family',
    /geist(?![\s_-]*mono)/i,
  )

  await page.keyboard.press('Escape')
  await expect(dialog).toHaveCount(0)
  await expect(trigger).toBeFocused()

  await trigger.click()
  await page.getByRole('dialog').getByRole('link', { name: 'Workflow' }).click()
  await expect(page).toHaveURL(/#workflow$/)
  await expect(page.getByRole('dialog')).toHaveCount(0)

  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)

  await page.setViewportSize({ width: 360, height: 780 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
})

test('menampilkan semua konten tanpa animasi saat reduced motion aktif', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await openLanding(page)

  for (const index of [0, 1, 2]) {
    await expect
      .poll(() =>
        page
          .locator('[data-reveal]')
          .nth(index)
          .evaluate((node) => getComputedStyle(node).opacity),
      )
      .toBe('1')
  }

  await expect(primaryNav(page)).toBeVisible()
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth)
  const viewport = await page.evaluate(() => document.documentElement.clientWidth)
  expect(overflow).toBe(viewport)
})

test('tetap terbaca dan bisa dinavigasi tanpa JavaScript', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, javaScriptEnabled: false })
  try {
    const page = await context.newPage()
    await page.goto('/')

    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.getByRole('img', { name: 'OXII', exact: true }).first()).toBeVisible()
    await expect(primaryNav(page)).toBeVisible()

    for (const index of [0, 1, 2]) {
      await expect
        .poll(() =>
          page
            .locator('[data-reveal]')
            .nth(index)
            .evaluate((node) => getComputedStyle(node).opacity),
        )
        .toBe('1')
    }

    await page.getByRole('link', { name: 'Explore OXII' }).click()
    await expect(page).toHaveURL(/#product$/)
  } finally {
    await context.close()
  }
})
