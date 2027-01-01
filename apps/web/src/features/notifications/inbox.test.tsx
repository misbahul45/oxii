import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { bffRequest } from '@/lib/api/bff-client'
import { Inbox } from './inbox'

vi.mock('@/lib/api/bff-client', () => ({ bffRequest: vi.fn() }))
const request = vi.mocked(bffRequest)
const notice = {
  id: '73380b25-9a2f-41a8-b548-053fce6c567c',
  title: 'Pengetahuan baru diterbitkan',
  category: 'knowledge',
  status: 'unread',
  version: 1,
  created_at: '2026-12-21T01:30:00Z',
}
const data = { items: [notice], unread: 1, categories: ['knowledge'], version: 2 }
function mount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <Inbox slug="tokoku" />
    </QueryClientProvider>,
  )
  return userEvent.setup()
}
afterEach(() => {
  cleanup()
  request.mockReset()
})
it('reads the latest count after marking one notice', async () => {
  request
    .mockResolvedValueOnce(data)
    .mockResolvedValueOnce({ status: 'read', version: 2 })
    .mockResolvedValueOnce({
      ...data,
      unread: 0,
      items: [{ ...notice, status: 'read', version: 2 }],
    })
  const user = mount()
  await user.click(await screen.findByRole('button', { name: /Pengetahuan baru/ }))
  expect(await screen.findByText('Semua sudah dibaca')).toBeTruthy()
  expect(request).toHaveBeenCalledWith(
    '/bff/notifications',
    expect.objectContaining({
      body: { workspace_slug: 'tokoku', notice_id: notice.id, version: 1 },
      headers: { 'Idempotency-Key': expect.any(String) },
    }),
  )
})
it('changes just one category with the current version', async () => {
  request
    .mockResolvedValueOnce({ ...data, items: [], unread: 0 })
    .mockResolvedValueOnce({ version: 3, categories: [] })
    .mockResolvedValueOnce({ ...data, version: 3, categories: [], items: [], unread: 0 })
  const user = mount()
  await user.click(await screen.findByRole('switch', { name: 'Pengetahuan' }))
  await waitFor(() => expect(request).toHaveBeenCalledTimes(3))
  expect(request.mock.calls[1]?.[1]?.body).toEqual({
    workspace_slug: 'tokoku',
    version: 2,
    categories: [],
  })
})
it('shows retry instead of an empty inbox on read errors', async () => {
  request.mockRejectedValueOnce(new Error()).mockResolvedValueOnce(data)
  const user = mount()
  await user.click(await screen.findByRole('button', { name: 'Coba lagi' }))
  expect(await screen.findByText(notice.title)).toBeTruthy()
})
