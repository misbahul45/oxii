import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { bffRequest } from '@/lib/api/bff-client'
import { OperationsPage } from './operations-page'
vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: () => ({ data: { workspace_slug: 'toko', name: 'Toko Utama' } }),
}))
vi.mock('@/lib/api/bff-client', () => ({ bffRequest: vi.fn() }))
const request = vi.mocked(bffRequest)
const product = {
  id: 'be278ced-e3ce-411d-9d2f-5ef129274e8e',
  name: 'Kopi',
  sku: 'KP-001',
  status: 'active',
}
function mount(operation = 'PRD-001', target?: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <OperationsPage operation={operation} target={target} />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}
afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})
it('finds a product by SKU and links its own archive route', async () => {
  request.mockResolvedValue({
    products: [product, { ...product, id: crypto.randomUUID(), name: 'Susu', sku: 'SS-002' }],
  })
  const user = mount()
  await user.type(await screen.findByRole('searchbox'), 'kp-0')
  expect(screen.queryByText('Susu')).toBeNull()
  expect(screen.getByRole('link', { name: 'Arsipkan produk' }).getAttribute('href')).toBe(
    '/products/' + product.id + '/archive',
  )
})
it('does not allow commands against unknown business records', async () => {
  request.mockResolvedValue({ products: [product] })
  mount('PRD-002', crypto.randomUUID())
  await screen.findByText(/Data tidak ditemukan/)
  expect(screen.queryByRole('button', { name: 'Arsipkan produk' })).toBeNull()
})
it('keeps a retry key for an identical submission and re-reads after success', async () => {
  request
    .mockResolvedValueOnce({ products: [product] })
    .mockRejectedValueOnce(new Error('network'))
    .mockResolvedValueOnce({ status: 'archived' })
    .mockResolvedValue({ products: [] })
  const user = mount('PRD-002', product.id)
  const submit = await screen.findByRole('button', { name: 'Arsipkan produk' })
  await user.click(submit)
  await screen.findByRole('alert')
  await user.click(submit)
  await waitFor(() => expect(request).toHaveBeenCalledTimes(4))
  expect(request.mock.calls[1]?.[1]?.headers).toEqual(request.mock.calls[2]?.[1]?.headers)
  expect(request.mock.calls[1]?.[1]?.body).toMatchObject({
    operation: 'PRD-002',
    target: product.id,
    values: { workspace_slug: 'toko' },
  })
})
