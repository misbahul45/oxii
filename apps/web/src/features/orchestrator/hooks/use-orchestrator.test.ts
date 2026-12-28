import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import { api, type JobDetail } from '@oxii/api-client'
import { createElement, type ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useOrchestratorExecution, useOrchestratorSummary } from './use-orchestrator'

vi.mock('@oxii/api-client', () => ({
  api: { getJob: vi.fn(), getJobEvents: vi.fn(), getJobSummary: vi.fn() },
}))

const job: JobDetail = {
  job_id: 'job-1',
  task: 'Task',
  job_type: 'agent_run',
  status: 'running',
  attempt_count: 1,
  max_attempts: 3,
  created_at: '2026-01-01',
  updated_at: '2026-01-01',
  result: null,
  error: null,
  checkpoint: { thread_id: 'thread-1', graph_version: 'v1' },
}

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return createElement(QueryClientProvider, { client }, children)
}

describe('useOrchestratorExecution', () => {
  beforeEach(() => vi.resetAllMocks())

  it('loads job status and events', async () => {
    vi.mocked(api.getJob).mockResolvedValue(job)
    vi.mocked(api.getJobEvents).mockResolvedValue({
      items: [
        {
          event_id: 'event-1',
          job_id: 'job-1',
          event_type: 'workflow_node',
          workflow_node: 'node-1',
          payload: null,
          created_at: '2026-01-01',
        },
      ],
    })
    const { result } = renderHook(() => useOrchestratorExecution('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.execution?.status).toBe('running')
    expect(result.current.execution?.current_node).toBe('node-1')
    expect(result.current.execution?.execution_timeline).toHaveLength(1)
  })

  it('reports a request failure', async () => {
    vi.mocked(api.getJob).mockRejectedValue(new Error('Request failed'))
    vi.mocked(api.getJobEvents).mockResolvedValue({ items: [] })
    const { result } = renderHook(() => useOrchestratorExecution('job-1'), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})

describe('useOrchestratorSummary', () => {
  beforeEach(() => vi.resetAllMocks())

  it('maps summary counts from the jobs API', async () => {
    vi.mocked(api.getJobSummary).mockResolvedValue({
      total: 18,
      by_status: { running: 2, queued: 5 },
      active: 7,
      completed: 10,
      failed: 1,
    })
    const { result } = renderHook(() => useOrchestratorSummary(), { wrapper })
    await waitFor(() => expect(result.current.isLoading).toBe(false))
    expect(result.current.summary?.total_running).toBe(2)
    expect(result.current.summary?.total_completed).toBe(10)
  })

  it('reports a request failure', async () => {
    vi.mocked(api.getJobSummary).mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useOrchestratorSummary(), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toBe('Request failed')
  })
})
