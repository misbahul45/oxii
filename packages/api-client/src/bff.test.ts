import { expect, spyOn, test } from 'bun:test'

import { api } from './index'

test.each([
  { path: '/bff/jobs?page=2', call: () => api.listJobs({ page: 2 }) },
  { path: '/bff/jobs/job-id', call: () => api.getJob({ id: 'job-id' }) },
  { path: '/bff/jobs', call: () => api.createJob({ task: 'Review inventory' }) },
  { path: '/bff/jobs/job-id/events', call: () => api.getJobEvents({ id: 'job-id' }) },
  { path: '/bff/jobs/summary', call: () => api.getJobSummary() },
  { path: '/bff/system/status', call: () => api.getSystemStatus() },
  { path: '/bff/agents', call: () => api.getAgents() },
])('sends authenticated browser requests to $path', async ({ path, call }) => {
  const fetcher = spyOn(globalThis, 'fetch').mockImplementation(async () =>
    Response.json({}, { status: 401 }),
  )

  try {
    await expect(call()).rejects.toMatchObject({ status: 401 })
    expect(fetcher).toHaveBeenCalledWith(path, expect.objectContaining({ credentials: 'same-origin' }))
  } finally {
    fetcher.mockRestore()
  }
})
