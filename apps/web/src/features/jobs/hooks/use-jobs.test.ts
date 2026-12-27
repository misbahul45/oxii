import { describe, it, expect, beforeEach, vi } from 'vitest'
import {
  useJobsList,
  useJobDetail,
  useJobEvents,
  useJobSummary,
} from './use-jobs'

describe('useJobsList', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch jobs list successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [
          { id: '1', task: 'Test job 1', status: 'queued' as const },
          { id: '2', task: 'Test job 2', status: 'completed' as const },
        ],
        total: 2,
        page: 1,
        page_size: 10,
      }),
    })

    const { jobs, total, page, isLoading } = useJobsList(1, 10)

    expect(jobs.length).toBe(2)
    expect(total).toBe(2)
    expect(page).toBe(1)
    expect(isLoading).toBe(false)
  })

  it('should filter by status', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [],
        total: 0,
        page: 1,
        page_size: 10,
      }),
    })

    const { isError } = useJobsList(1, 10, 'completed')

    expect(isError).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useJobsList(1, 10)

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load jobs')
  })
})

describe('useJobDetail', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch job detail successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        job_id: 'job-1',
        task: 'Test task',
        job_type: 'agent_run' as const,
        status: 'completed' as const,
        attempt_count: 1,
        max_attempts: 3,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        result: { provider: 'openai', result: 'success' },
        error: null,
        checkpoint: {
          thread_id: 'thread-1',
          graph_version: 'v1',
          run_id: 'run-1',
          status: 'completed',
        },
        timing: {
          duration_ms: 5000,
          attempt_count: 1,
          max_attempts: 3,
        },
        events: [],
      }),
    })

    const { job, isLoading } = useJobDetail('job-1')

    expect(job?.job.id).toBe('job-1')
    expect(job?.job.task).toBe('Test task')
    expect(job?.job.status).toBe('completed' as const)
    expect(isLoading).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useJobDetail('job-1')

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load job detail')
  })
})

describe('useJobEvents', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch job events successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [
          { event_id: '1', job_id: 'job-1', event_type: 'job_created', message: 'Job created' },
          { event_id: '2', job_id: 'job-1', event_type: 'execution_started', message: 'Execution started' },
        ],
      }),
    })

    const { events, isLoading } = useJobEvents('job-1')

    expect(events.length).toBe(2)
    expect(isLoading).toBe(false)
  })

  it('should handle empty events', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [],
      }),
    })

    const { events, isLoading } = useJobEvents('job-1')

    expect(events.length).toBe(0)
    expect(isLoading).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useJobEvents('job-1')

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load job events')
  })
})

describe('useJobSummary', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch job summary successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        total: 10,
        by_status: { queued: 3, running: 2, completed: 4, failed: 1 },
        completed: 4,
        failed: 1,
        cancelled: 0,
        active: 5,
      }),
    })

    const { summary, isLoading } = useJobSummary()

    expect(summary?.total).toBe(10)
    expect(summary?.completed).toBe(4)
    expect(isLoading).toBe(false)
  })

  it('should handle user filter', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        total: 5,
        by_status: { queued: 2, completed: 3 },
        completed: 3,
        failed: 0,
        cancelled: 0,
        active: 2,
      }),
    })

    const { summary } = useJobSummary('user-123')

    expect(summary?.total).toBe(5)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useJobSummary()

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load job summary')
  })
})