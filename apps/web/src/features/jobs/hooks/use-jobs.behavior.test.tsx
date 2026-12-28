import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import { api } from '@oxii/api-client'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

import { useJobsList } from './use-jobs'

vi.mock('@oxii/api-client', () => ({
  api: { listJobs: vi.fn() },
}))

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>
}

describe('useJobsList', () => {
  it('returns no error when the request succeeds', async () => {
    vi.mocked(api.listJobs).mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 })
    const { result } = renderHook(() => useJobsList(), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.error).toBeNull()
  })

  it('returns the request error when the request fails', async () => {
    vi.mocked(api.listJobs).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useJobsList(), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})
