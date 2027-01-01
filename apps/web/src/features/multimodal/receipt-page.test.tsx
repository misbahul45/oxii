import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, it, expect, vi } from 'vitest'
import { bffRequest } from '@/lib/api/bff-client'
import { ReceiptPage } from './receipt-page'
vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: () => ({ data: { workspace_slug: 'toko' } }),
}))
vi.mock('@/lib/api/bff-client', () => ({ bffRequest: vi.fn() }))
const api = vi.mocked(bffRequest)
const receipt = {
  document_id: crypto.randomUUID(),
  merchant: 'Toko A',
  total: 12000,
  confidence: 90,
  version: 1,
  status: 'previewed',
  created_at: new Date().toISOString(),
  digest: 'a'.repeat(64),
}
function setup() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <ReceiptPage />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}
afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})
it('shows an unsaved change before sending a versioned correction', async () => {
  api
    .mockResolvedValueOnce({ receipts: [receipt] })
    .mockResolvedValueOnce({
      ...receipt,
      total: 13500,
      version: 2,
      corrected_at: new Date().toISOString(),
    })
    .mockResolvedValue({
      receipts: [{ ...receipt, total: 13500, version: 2, corrected_at: new Date().toISOString() }],
    })
  const user = setup()
  const field = await screen.findByLabelText('Total (Rp)')
  await user.clear(field)
  await user.type(field, '13500')
  expect(screen.getByTestId('receipt-total').textContent).toContain('13.500')
  expect(api).toHaveBeenCalledTimes(1)
  await user.click(screen.getByRole('button', { name: 'Simpan koreksi' }))
  expect(api).toHaveBeenCalledWith(
    '/bff/multimodal',
    expect.objectContaining({
      body: expect.objectContaining({
        expected_version: 1,
        total: 13500,
        document_id: receipt.document_id,
      }),
    }),
  )
  expect((await screen.findByText('Koreksi tersimpan.')).hidden).toBe(false)
})
it('does not upload empty files', async () => {
  api.mockResolvedValue({ receipts: [] })
  const user = setup()
  await user.upload(
    await screen.findByLabelText('Foto nota'),
    new File([], 'empty.png', { type: 'image/png' }),
  )
  expect((await screen.findByRole('alert')).textContent).toContain('tidak kosong')
  expect(api).toHaveBeenCalledTimes(1)
})
