import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, renderHook, waitFor } from '@testing-library/react'
import { createElement, type ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bffRequest } from '@/lib/api/bff-client'
import { useCopilot } from './use-copilot'

vi.mock('@/lib/api/bff-client', () => ({ bffRequest: vi.fn() }))
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  return createElement(QueryClientProvider, { client }, children)
}

describe('useCopilot', () => {
  beforeEach(() => vi.resetAllMocks())

  it('submits a task to the jobs endpoint', async () => {
    vi.mocked(bffRequest).mockResolvedValue({
      job_id: 'job-123',
      status: 'queued',
      request_id: 'req-1',
    })
    const { result } = renderHook(() => useCopilot(), { wrapper })
    await act(async () => {
      await result.current.submitTask.mutateAsync('Test task')
    })
    expect(bffRequest).toHaveBeenCalledWith('/bff/jobs', {
      method: 'POST',
      body: { task: 'Test task' },
    })
    await waitFor(() => expect(result.current.isRunning).toBe(false))
  })

  it('rejects an empty task without making a request', async () => {
    const { result } = renderHook(() => useCopilot(), { wrapper })
    await act(async () => {
      await expect(result.current.submitTask.mutateAsync('')).rejects.toThrow(
        'Task must not be empty',
      )
    })
    expect(bffRequest).not.toHaveBeenCalled()
  })

  it('reports submission errors', async () => {
    vi.mocked(bffRequest).mockRejectedValue(new Error('Submission failed'))
    const { result } = renderHook(() => useCopilot(), { wrapper })
    await act(async () => {
      await expect(result.current.submitTask.mutateAsync('Task')).rejects.toThrow(
        'Submission failed',
      )
    })
    await waitFor(() => expect(result.current.lastError).toBe('Submission failed'))
  })
})
