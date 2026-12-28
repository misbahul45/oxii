import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import { api } from '@oxii/api-client'
import { createElement, type ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useDashboardJobs, useDashboardSummary } from './use-dashboard'

vi.mock('@oxii/api-client', () => ({ api: { listJobs: vi.fn(), getJobSummary: vi.fn() } }))

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return createElement(QueryClientProvider, { client }, children)
}

describe('useDashboardJobs', () => {
  beforeEach(() => vi.resetAllMocks())

  it('returns the jobs and pagination from the API', async () => {
    vi.mocked(api.listJobs).mockResolvedValue({ items: [], total: 2, page: 1, page_size: 10 })
    const { result } = renderHook(() => useDashboardJobs(1, 10), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.total).toBe(2)
    expect(result.current.error).toBeNull()
  })

  it('reports a request failure', async () => {
    vi.mocked(api.listJobs).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useDashboardJobs(), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })

  it('passes the selected status to the API', async () => {
    vi.mocked(api.listJobs).mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 })
    const { result } = renderHook(() => useDashboardJobs(1, 10, 'completed'), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(api.listJobs).toHaveBeenCalledWith(expect.objectContaining({ status: 'completed' }))
  })
})

describe('useDashboardSummary', () => {
  beforeEach(() => vi.resetAllMocks())

  it('returns summary counts', async () => {
    vi.mocked(api.getJobSummary).mockResolvedValue({
      total: 10,
      by_status: {},
      completed: 4,
      failed: 1,
      active: 5,
    })
    const { result } = renderHook(() => useDashboardSummary(), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.summary?.total).toBe(10)
    expect(result.current.summary?.completed).toBe(4)
    expect(result.current.error).toBeNull()
  })

  it('reports a request failure', async () => {
    vi.mocked(api.getJobSummary).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useDashboardSummary(), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})
