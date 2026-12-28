'use client'

import { useState } from 'react'
import Link from 'next/link'

import { Button } from '@/components/ui/button'
import { useJobsList } from '@/features/jobs/hooks/use-jobs'
import { formatDate } from '@/lib/format'
import type { JobStatus } from '@/lib/types/api'

const statuses: JobStatus[] = ['queued', 'running', 'completed', 'failed', 'dispatch_failed']

export function JobList() {
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState<JobStatus | undefined>()
  const { jobs, totalPages, isLoading, error } = useJobsList(page, 10, status)

  return (
    <main className="mx-auto w-full max-w-6xl p-6">
      <h1 className="type-page-heading">Jobs</h1>
      <label className="mt-4 block">
        Status
        <select
          className="ml-2 rounded border p-2"
          value={status ?? ''}
          onChange={(event) => {
            const selected = statuses.find((item) => item === event.target.value)
            setStatus(selected)
            setPage(1)
          }}
        >
          <option value="">All</option>
          {statuses.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </label>
      {isLoading ? <p>Loading jobs...</p> : null}
      {error ? <p role="alert">{error}</p> : null}
      {!isLoading && !error && jobs.length === 0 ? <p>No jobs found</p> : null}
      {jobs.length > 0 ? (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr>
                <th>Task</th>
                <th>Status</th>
                <th>Created</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.job_id}>
                  <td>{job.task}</td>
                  <td>{job.status}</td>
                  <td className="tabular-nums">{formatDate(job.created_at)}</td>
                  <td>
                    <Link href={`/jobs/${job.job_id}`}>View</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {totalPages > 1 ? (
        <div className="mt-4 flex items-center gap-4">
          <Button variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Previous
          </Button>
          <span className="tabular-nums">
            Page {page} of {totalPages}
          </span>
          <Button variant="outline" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
            Next
          </Button>
        </div>
      ) : null}
    </main>
  )
}
