import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import { api, type JobDetail } from '@oxii/api-client'
import { createElement, type ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useJobDetail, useJobEvents, useJobsList, useJobSummary } from './use-jobs'

vi.mock('@oxii/api-client', () => ({
  api: { listJobs: vi.fn(), getJob: vi.fn(), getJobEvents: vi.fn(), getJobSummary: vi.fn() },
}))

const job: JobDetail = {
  job_id: 'job-1',
  task: 'Test task',
  job_type: 'agent_run',
  status: 'completed',
  attempt_count: 1,
  max_attempts: 3,
  created_at: '2026-01-01',
  updated_at: '2026-01-01',
  result: null,
  error: null,
}

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return createElement(QueryClientProvider, { client }, children)
}

beforeEach(() => vi.resetAllMocks())

describe('useJobsList', () => {
  it('returns the job list', async () => {
    vi.mocked(api.listJobs).mockResolvedValue({ items: [job], total: 1, page: 1, page_size: 10 })
    const { result } = renderHook(() => useJobsList(1, 10), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.jobs[0]?.job_id).toBe('job-1')
    expect(result.current.total).toBe(1)
  })

  it('passes the status filter', async () => {
    vi.mocked(api.listJobs).mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 })
    const { result } = renderHook(() => useJobsList(1, 10, 'completed'), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(api.listJobs).toHaveBeenCalledWith(expect.objectContaining({ status: 'completed' }))
  })

  it('reports request errors', async () => {
    vi.mocked(api.listJobs).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useJobsList(), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})

describe('useJobDetail', () => {
  it('returns the requested job', async () => {
    vi.mocked(api.getJob).mockResolvedValue(job)
    const { result } = renderHook(() => useJobDetail('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.job?.job_id).toBe('job-1')
    expect(result.current.job?.task).toBe('Test task')
    expect(result.current.job?.status).toBe('completed')
  })

  it('reports request errors', async () => {
    vi.mocked(api.getJob).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useJobDetail('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})

describe('useJobEvents', () => {
  it('returns job events', async () => {
    vi.mocked(api.getJobEvents).mockResolvedValue({
      items: [
        {
          event_id: '1',
          job_id: 'job-1',
          event_type: 'created',
          payload: null,
          created_at: '2026-01-01',
        },
      ],
    })
    const { result } = renderHook(() => useJobEvents('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.events).toHaveLength(1)
  })

  it('returns an empty list when there are no events', async () => {
    vi.mocked(api.getJobEvents).mockResolvedValue({ items: [] })
    const { result } = renderHook(() => useJobEvents('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.events).toEqual([])
  })

  it('reports request errors', async () => {
    vi.mocked(api.getJobEvents).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useJobEvents('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})

describe('useJobSummary', () => {
  it('returns summary counts', async () => {
    vi.mocked(api.getJobSummary).mockResolvedValue({
      total: 10,
      by_status: {},
      completed: 4,
      failed: 1,
      active: 5,
    })
    const { result } = renderHook(() => useJobSummary(), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.summary?.total).toBe(10)
    expect(result.current.summary?.completed).toBe(4)
  })

  it('requests the authenticated session summary', async () => {
    vi.mocked(api.getJobSummary).mockResolvedValue({
      total: 5,
      by_status: {},
      completed: 3,
      failed: 0,
      active: 2,
    })
    const { result } = renderHook(() => useJobSummary(), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.summary?.total).toBe(5)
    expect(api.getJobSummary).toHaveBeenCalledWith(
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
  })

  it('reports request errors', async () => {
    vi.mocked(api.getJobSummary).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useJobSummary(), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})
