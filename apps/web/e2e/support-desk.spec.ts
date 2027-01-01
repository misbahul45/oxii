import { expect, test } from '@playwright/test'
import { signIn } from './d3-auth'

test('USER opens a ticket, approves limited access and redacts the original', async ({ page }) => {
  await signIn(page)
  await page.goto('/support')
  const subject = 'Tiket ' + Date.now()
  await page.getByLabel('Kode insiden').fill('INC-' + Date.now())
  await page.getByLabel('Judul tiket').fill(subject)
  await page.getByLabel('Uraian').fill('Mohon cek penagihan')
  await page.getByLabel('Alasan izin dukungan').fill('Tinjau hanya tiket ini')
  await page.getByRole('button', { name: 'Buka tiket' }).click()
  await page.getByRole('button', { name: subject }).click()
  await page.getByLabel('Ringkasan aman').fill('Masalah tagihan')
  await page.getByRole('button', { name: 'Sunting isi tiket' }).click()
  await expect(page.getByText('Masalah tagihan', { exact: true })).toBeVisible()
})
