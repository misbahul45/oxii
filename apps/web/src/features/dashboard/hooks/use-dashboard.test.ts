import { describe, it, expect, beforeEach, vi } from 'vitest'
import { useDashboardJobs, useDashboardSummary } from './use-dashboard'

describe('useDashboardJobs', () => {
  beforeEach(() => {
    // Mock fetch
    global.fetch = vi.fn()
  })

  it('should fetch jobs successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [
          { id: '1', task: 'Test task 1', status: 'queued' as const, created_at: new Date().toISOString() },
          { id: '2', task: 'Test task 2', status: 'completed' as const, created_at: new Date().toISOString() },
        ],
        total: 2,
        page: 1,
        page_size: 10,
      }),
    })

    const { jobs, total, page, isLoading } = useDashboardJobs(1, 10)

    expect(jobs.length).toBe(2)
    expect(total).toBe(2)
    expect(page).toBe(1)
    expect(isLoading).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
      statusText: 'Not Found',
    })

    const { error, isLoading } = useDashboardJobs(1, 10)

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load jobs')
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

    const { jobs, isError } = useDashboardJobs(1, 10, 'completed')

    expect(isError).toBe(false)
    // Status filter is passed but we test the hook doesn't crash
  })
})

describe('useDashboardSummary', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should fetch summary successfully', async () => {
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

    const { summary, isLoading } = useDashboardSummary()

    expect(summary?.total).toBe(10)
    expect(summary?.completed).toBe(4)
    expect(isLoading).toBe(false)
  })

  it('should handle error when fetch fails', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
    })

    const { error, isLoading } = useDashboardSummary()

    expect(isLoading).toBe(false)
    expect(error).toBe('Failed to load summary')
  })
})