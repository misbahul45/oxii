import { readFileSync } from 'node:fs'
import { expect, type Page } from '@playwright/test'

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

export async function signIn(page: Page, role: 'USER' | 'ADMIN' = 'USER'): Promise<void> {
  const email = role === 'USER' ? credential('OXII_DEMO_EMAIL') : process.env.OXII_ADMIN_EMAIL
  const password =
    role === 'USER' ? credential('OXII_DEMO_PASSWORD') : process.env.OXII_ADMIN_PASSWORD
  if (!email || !password) throw new Error('Missing local login fixture')
  await page.goto('/login')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Sandi', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Masuk', exact: true }).click()
  await expect(page).toHaveURL(role === 'ADMIN' ? /\/admin\/plans/ : /\/dashboard/, {
    timeout: 20000,
  })
}
