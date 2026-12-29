import { expect, test } from '@playwright/test'

const viewports = [
  { width: 360, height: 800 },
  { width: 390, height: 844 },
  { width: 768, height: 960 },
  { width: 1024, height: 768 },
  { width: 1440, height: 900 },
  { width: 1920, height: 1080 },
]

test('loads display, interface, and technical fonts and preserves landing layout', async ({
  page,
}) => {
  await page.goto('/')
  await expect(page.locator('[data-oxii-header]')).toBeAttached()

  const roles = [
    ['main h1', /space.?grotesk/i, '600'],
    ['#product h2', /space.?grotesk/i, '600'],
    ['[data-oxii-hero] p', /geist(?![\\s_-]*mono)/i, '400'],
    ['[data-oxii-hero] [data-slot=button]', /geist(?![\\s_-]*mono)/i, '600'],
    ['nav[aria-label="Main navigation"] a[href="#product"]', /geist(?![\\s_-]*mono)/i, '500'],
  ] as const

  for (const [selector, family, weight] of roles) {
    const element = page.locator(selector).first()
    await expect(element).toHaveCSS('font-family', family)
    await expect(element).toHaveCSS('font-weight', weight)
    const loaded = await element.evaluate(async (node) => {
      const style = getComputedStyle(node)
      const primaryFamily = style.fontFamily.split(',')[0]
      const faces = await document.fonts.load(
        `${style.fontWeight} ${style.fontSize} ${primaryFamily}`,
      )
      return faces.some((face) => face.status === 'loaded')
    })
    expect(loaded).toBe(true)
  }

  const technicalFamily = await page.evaluate(() => {
    const probe = document.createElement('span')
    probe.className = 'font-mono'
    probe.textContent = '0'
    document.body.append(probe)
    const family = getComputedStyle(probe).fontFamily
    probe.remove()
    return family
  })
  expect(technicalFamily).toMatch(/geist[\s_-]*mono/i)

  for (const viewport of viewports) {
    await page.setViewportSize(viewport)
    const hero = page.getByRole('heading', { level: 1 })
    await expect(hero).toBeVisible()
    await expect.poll(() => hero.evaluate((node) => node.scrollWidth - node.clientWidth)).toBe(0)
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ),
    ).toBe(0)
  }
})

test('renders sign-in heading with Space Grotesk and interface controls with Geist', async ({
  page,
}) => {
  await page.goto('/login')
  await expect(page.getByRole('heading', { name: 'Masuk ke OXII', level: 1 })).toHaveCSS(
    'font-family',
    /space.?grotesk/i,
  )
  await expect(page.getByLabel('Email')).toHaveCSS('font-family', /geist(?![\s_-]*mono)/i)
  await expect(page.getByRole('button', { name: 'Masuk', exact: true })).toHaveCSS(
    'font-family',
    /geist(?![\s_-]*mono)/i,
  )
})
