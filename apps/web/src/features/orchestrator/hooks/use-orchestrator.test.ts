import { describe, it, expect, beforeEach, vi } from 'vitest'
import { useOrchestratorExecution, useOrchestratorSummary } from './use-orchestrator'

describe('useOrchestratorExecution', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch execution data successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        job_id: 'job-1',
        status: 'running' as const,
        current_node: 'node-1',
        graph_version: 'v1',
        thread_id: 'thread-1',
        result: null,
        errors: [],
        checkpoint_id: 'checkpoint-1',
        execution_timeline: [
          { node: 'node-1', started_at: new Date().toISOString(), completed_at: null },
        ],
      }),
    })

    const { execution, isLoading } = useOrchestratorExecution('job-1')

    expect(execution?.status).toBe('running')
    expect(execution?.current_node).toBe('node-1')
    expect(isLoading).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useOrchestratorExecution('job-1')

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load execution')
  })
})

describe('useOrchestratorSummary', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch orchestrator summary successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        total_running: 2,
        total_queued: 5,
        total_completed: 10,
        total_failed: 1,
      }),
    })

    const { summary, isLoading } = useOrchestratorSummary()

    expect(summary?.total_running).toBe(2)
    expect(summary?.total_completed).toBe(10)
    expect(isLoading).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useOrchestratorSummary()

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load orchestrator summary')
  })
})