import { test, expect } from '@playwright/test'
import { signIn } from './d3-auth'

test('USER confirms only valid catalog rows and reopens the result', async ({ page }) => {
  await signIn(page)
  await page.goto('/import-sync')
  await page.getByRole('button', { name: 'Pratinjau baris' }).click()
  await expect(page.getByText('Berkas CSV kosong atau tidak terbaca.')).toBeVisible()
  const sku = 'QA-' + Date.now()
  await page
    .getByLabel('Isi CSV')
    .fill('sku,name,price\n' + sku + ',Kopi,18000\n,Baris gagal,13000')
  await page.getByRole('button', { name: 'Pratinjau baris' }).click()
  await page.getByRole('link', { name: 'Konfirmasi impor sebagian' }).click()
  await page.getByRole('button', { name: /Terapkan baris valid/ }).click()
  await expect(page.getByText(/1 baris diterapkan, 1 baris gagal/).first()).toBeVisible()
  await page.reload()
  await expect(page.getByText(sku, { exact: false }).first()).toBeVisible()
  await expect(page.getByRole('button', { name: /Terapkan baris valid/ })).toHaveCount(0)
})
