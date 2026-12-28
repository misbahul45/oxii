import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { JobDetailPage } from './job-detail'

vi.mock('next/navigation', () => ({ useParams: () => ({ id: 'job-1' }) }))
vi.mock('next/link', () => ({
  default: ({ children, href }: { children: string; href: string }) => (
    <a href={href}>{children}</a>
  ),
}))
vi.mock('@/features/jobs/hooks/use-jobs', () => ({
  useJobDetail: (id: string) => ({
    isLoading: false,
    error: null,
    job: {
      job_id: id,
      task: 'Review data',
      status: 'completed',
      created_at: '2026-01-01',
      updated_at: '2026-01-01',
      attempt_count: 1,
      max_attempts: 3,
    },
  }),
  useJobEvents: () => ({ events: [{ event_id: 'event-1', event_type: 'completed' }], error: null }),
}))

describe('JobDetailPage', () => {
  it('renders the job and its events for the route ID', () => {
    render(<JobDetailPage />)
    expect(screen.getByText('Task: Review data')).toBeTruthy()
    expect(screen.getByText('Status: completed')).toBeTruthy()
    expect(screen.getByText('completed')).toBeTruthy()
  })
})
