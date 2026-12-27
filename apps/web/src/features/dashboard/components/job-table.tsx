'use client'

import type { JobDetail, JobStatus } from '@/lib/types/api'
import { StatusBadge } from '@/components/shared/status-badge'
import { formatDate } from '@/lib/format'

interface JobTableProps {
  jobs: JobDetail[]
  total: number
  page: number
  pageSize: number
  onJobDetail: (jobId: string) => void
  statusFilter?: JobStatus
}

export function JobTable({
  jobs,
  total,
  onJobDetail,
  statusFilter,
}: JobTableProps) {
  const emptyStateMessage = statusFilter
    ? `No jobs found with status: ${statusFilter}`
    : 'No jobs found'

  if (jobs.length === 0) {
    return (
      <div className="col-span-full text-center py-8 text-muted-foreground">
        <svg
          className="mx-auto mb-3 size-12 opacity-50"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1"
        >
          <circle cx="9" cy="21" r="1" />
          <circle cx="20" cy="21" r="1" />
          <path d="M1 1l4 4m5 5l4 4m3 -8l4 4" />
        </svg>
        <p className="text-base font-medium">{emptyStateMessage}</p>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full caption-bottom text-sm">
        <caption className="p-4 font-medium text-muted-foreground mb-2">
          {total} job{total > 1 ? 's' : ''}
        </caption>
        <thead>
          <tr>
            <th className="p-4 text-left text-xs font-medium text-muted-foreground border-b">
              Task
            </th>
            <th
              className="p-4 text-left text-xs font-medium text-muted-foreground border-b"
            >
              Status
            </th>
            <th
              className="p-4 text-left text-xs font-medium text-muted-foreground border-b"
            >
              Created
            </th>
            <th
              className="p-4 text-left text-xs font-medium text-muted-foreground border-b"
              style={{ width: '120px' }}
            >
              Actions
            </th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((job) => (
            <tr key={job.job_id} className="border-b hover:bg-card/50">
              <td className="p-4 font-medium">
                {job.task?.substring(0, 50)}{job.task?.length > 50 && '...'}
              </td>
              <td className="p-4">
                <StatusBadge>{job.status}</StatusBadge>
              </td>
              <td className="p-4 text-xs text-muted-foreground">
                {formatDate(job.created_at)}
              </td>
              <td className="p-4">
                <button
                  onClick={() => onJobDetail(job.job_id)}
                  className="underline underline-offset-1 hover:text-primary flex items-center gap-1"
                  aria-label="View job details"
                >
                  View
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
