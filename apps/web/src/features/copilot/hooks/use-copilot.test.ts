import { describe, it, expect, beforeEach, vi } from 'vitest'
import { useCopilot } from './use-copilot'

describe('useCopilot', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  it('should submit task successfully', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        job_id: 'job-123',
        status: 'queued' as const,
        request_id: 'req-1',
      }),
    })

    const { submitTask, isRunning } = useCopilot()

    await submitTask.mutateAsync({ task: 'Test task description' })

    expect(isRunning).toBe(false)
  })

  it('should handle empty task validation', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
    })

    const { submitTask } = useCopilot()

    await submitTask.mutateAsync({ task: '' })
  })

  it('should handle submission error', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: false,
      statusText: 'Bad Request',
    })

    const { submitTask, lastError } = useCopilot()

    await submitTask.mutateAsync({ task: 'Test task' })

    expect(lastError).toBe('Failed to submit task')
  })
})