import { expect, test } from '@playwright/test'
import { signIn } from './d3-auth'

test('USER previews a photo, corrects the amount, and reopens the saved version', async ({
  page,
}) => {
  await signIn(page)
  await page.goto('/multimodal')
  const name = 'TOKO KOPI'
  const png = await page.evaluate((merchant) => {
    const canvas = document.createElement('canvas')
    canvas.width = 840
    canvas.height = 300
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = 'white'
    ctx.fillRect(0, 0, 840, 300)
    ctx.fillStyle = 'black'
    ctx.font = '58px Arial'
    ctx.fillText(merchant, 36, 90)
    ctx.fillText('TOTAL RP 25000', 36, 190)
    return canvas.toDataURL().split(',')[1]!
  }, name)
  await page
    .getByLabel('Foto nota')
    .setInputFiles({ name: 'nota.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') })
  await expect(page.getByLabel('Total (Rp)')).toHaveValue('25000', { timeout: 20000 })
  await page.getByLabel('Total (Rp)').fill('27500')
  await expect(page.getByTestId('receipt-total')).toContainText('27.500')
  await page.getByRole('button', { name: 'Simpan koreksi' }).click()
  await expect(page.getByText('Koreksi tersimpan.')).toBeVisible()
  await page.goto('/documents/corrections')
  await expect(page.getByLabel('Total (Rp)')).toHaveValue('27500')
  await expect(page.getByText('Belum dibukukan', { exact: false })).toBeVisible()
})
