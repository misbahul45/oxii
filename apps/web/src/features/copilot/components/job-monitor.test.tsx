import '@testing-library/jest-dom/vitest'
import {
  defaultScheduler,
  notifyManager,
  QueryClient,
  QueryClientProvider,
} from '@tanstack/react-query'
import { api, type JobDetail, type JobEventItem } from '@oxii/api-client'
import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { JobMonitor } from './job-monitor'

vi.mock('@oxii/api-client', () => ({
  api: { listJobs: vi.fn(), getJobEvents: vi.fn() },
}))

function makeJob(overrides: Partial<JobDetail> = {}): JobDetail {
  return {
    job_id: 'job-1',
    task: 'Prompt yang tidak boleh ditampilkan',
    job_type: 'agent_run',
    status: 'running',
    attempt_count: 1,
    max_attempts: 3,
    created_at: '2026-01-01T10:00:00Z',
    updated_at: '2026-01-01T10:01:00Z',
    result: { secret: 'result-secret' },
    error: null,
    ...overrides,
  }
}

function makeEvent(overrides: Partial<JobEventItem> = {}): JobEventItem {
  return {
    event_id: 'event-1',
    job_id: 'job-1',
    event_type: 'execution_started',
    workflow_node: null,
    message: 'Raw event message',
    payload: { token: 'event-secret' },
    created_at: '2026-01-01T10:01:00Z',
    ...overrides,
  }
}

function listResponse(items: JobDetail[]) {
  return { items, page: 1, page_size: 50, total: items.length }
}

function renderMonitor() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <JobMonitor />
    </QueryClientProvider>,
  )
}

async function flushQueries() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0)
    await Promise.resolve()
    await Promise.resolve()
  })
}

afterEach(() => {
  cleanup()
  notifyManager.setScheduler(defaultScheduler)
  vi.useRealTimers()
  vi.resetAllMocks()
})

describe('JobMonitor', () => {
  it('lists durable jobs separately from chat without prompts or creation controls', async () => {
    vi.mocked(api.listJobs).mockResolvedValue(listResponse([makeJob()]))

    renderMonitor()

    expect(await screen.findByRole('heading', { name: 'Pekerjaan latar belakang' })).toBeTruthy()
    const jobButton = await screen.findByRole('button', { name: /job-1/ })
    expect(screen.getByText(/terpisah dari percakapan copilot/i)).toBeTruthy()
    expect(screen.getByText('Berjalan')).toBeTruthy()
    expect(jobButton).toBeTruthy()
    expect(screen.queryByText(/Prompt yang tidak boleh/)).toBeNull()
    expect(screen.queryByRole('button', { name: /buat pekerjaan|pekerjaan baru/i })).toBeNull()
    expect(api.listJobs).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, page_size: 50, signal: expect.any(AbortSignal) }),
    )
  })

  it('shows selected job progress and Indonesian events without raw payloads', async () => {
    vi.mocked(api.listJobs).mockResolvedValue(listResponse([makeJob()]))
    vi.mocked(api.getJobEvents).mockResolvedValue({
      items: [
        makeEvent(),
        makeEvent({
          event_id: 'event-2',
          event_type: 'workflow_node',
          workflow_node: 'validate_input',
          message: null,
          payload: null,
        }),
      ],
    })
    const user = userEvent.setup()

    renderMonitor()
    await user.click(await screen.findByRole('button', { name: /job-1/ }))

    expect(await screen.findByText('Eksekusi dimulai')).toBeTruthy()
    expect(screen.getByText('Memvalidasi masukan')).toBeTruthy()
    expect(screen.getByText('Percobaan 1 dari 3')).toBeTruthy()
    expect(screen.queryByText('execution_started')).toBeNull()
    expect(screen.queryByText(/Raw event message|event-secret|result-secret/)).toBeNull()
    expect(api.getJobEvents).toHaveBeenCalledWith(
      expect.objectContaining({ id: 'job-1', signal: expect.any(AbortSignal) }),
    )
  })

  it('polls active jobs on a bounded interval and stops at a terminal state', async () => {
    notifyManager.setScheduler((callback) => callback())
    vi.useFakeTimers()
    vi.mocked(api.listJobs)
      .mockResolvedValueOnce(listResponse([makeJob()]))
      .mockResolvedValueOnce(listResponse([makeJob({ status: 'completed' })]))

    renderMonitor()
    await flushQueries()

    expect(screen.getByText('Berjalan')).toBeTruthy()
    expect(api.listJobs).toHaveBeenCalledTimes(1)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })
    await flushQueries()

    expect(api.listJobs).toHaveBeenCalledTimes(2)
    expect(screen.getByText('Selesai')).toBeTruthy()

    await act(async () => {
      await vi.advanceTimersByTimeAsync(10000)
    })
    await flushQueries()

    expect(api.listJobs).toHaveBeenCalledTimes(2)
  })

  it('keeps the last good data visible when a manual reload fails', async () => {
    vi.mocked(api.listJobs).mockResolvedValue(listResponse([makeJob()]))
    vi.mocked(api.getJobEvents).mockResolvedValue({ items: [makeEvent()] })
    const user = userEvent.setup()

    renderMonitor()
    await user.click(await screen.findByRole('button', { name: /job-1/ }))
    expect(await screen.findByText('Eksekusi dimulai')).toBeTruthy()

    vi.mocked(api.listJobs).mockRejectedValueOnce(new Error('raw-list-secret'))
    vi.mocked(api.getJobEvents).mockRejectedValueOnce(new Error('raw-events-secret'))
    await user.click(screen.getByRole('button', { name: 'Muat ulang' }))

    expect(await screen.findByText(/Pembaruan daftar gagal/)).toBeTruthy()
    expect(screen.getByRole('button', { name: /job-1/ })).toBeTruthy()
    expect(screen.getByText('Eksekusi dimulai')).toBeTruthy()
    expect(screen.queryByText(/raw-list-secret|raw-events-secret/)).toBeNull()
  })

  it('offers a safe reload state when the initial list request fails', async () => {
    vi.mocked(api.listJobs).mockRejectedValue(new Error('initial-secret'))

    renderMonitor()

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Daftar pekerjaan belum dapat dimuat.',
    )
    expect(screen.getByRole('button', { name: 'Muat ulang' })).toBeTruthy()
    expect(screen.queryByText(/initial-secret/)).toBeNull()
  })
})
