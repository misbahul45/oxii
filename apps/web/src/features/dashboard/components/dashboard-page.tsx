'use client'

import Image from 'next/image'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'
import { canAccessKnowledge } from '@/features/knowledge/access'
import { useDashboardJobs, useDashboardSummary } from '@/features/dashboard/hooks/use-dashboard'
import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import oxiiLogo from '../../../../public/logo.png'

export default function DashboardPage() {
  const router = useRouter()
  const { data: workspace } = useCurrentWorkspace()

  // Check authentication on client mount
  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const { jobs, total, isLoading, error } = useDashboardJobs(1, 10)
  const { summary, isLoading: summaryLoading, error: summaryError } = useDashboardSummary()

  const activeCount = summary?.active ?? 0

  if (isLoading || summaryLoading) {
    return (
      <div className="flex min-h-svh flex-col items-center justify-center py-12">
        <span className="text-lg text-muted-foreground">Loading dashboard...</span>
      </div>
    )
  }

  if (error || summaryError) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-6">
        <p className="text-red-600">{error || summaryError}</p>
      </div>
    )
  }

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <Card>
          <CardHeader className="gap-3">
            <Image src={oxiiLogo} alt="OXII" sizes="112px" className="h-auto w-28" />
            <h1 className="type-page-heading">Dashboard</h1>
            {canAccessKnowledge(workspace) && (
              <Button asChild variant="outline" className="w-fit">
                <Link href="/knowledge">Pengetahuan</Link>
              </Button>
            )}
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {/* Total Jobs Card */}
              <div className="rounded-lg border p-4 transition-colors hover:border-primary">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Total Jobs</p>
                    <p className="text-2xl font-bold tabular-nums">{total}</p>
                  </div>
                  <div className="rounded-lg bg-primary/10 p-3">
                    <svg
                      className="size-5 text-primary"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1"
                    >
                      <path d="M3 3v18h18" />
                    </svg>
                  </div>
                </div>
              </div>

              {/* Completed Card */}
              <div className="rounded-lg border p-4 transition-colors hover:border-primary">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Completed</p>
                    <p className="text-2xl font-bold text-ring tabular-nums">
                      {summary?.completed ?? 0}
                    </p>
                  </div>
                  <div className="rounded-lg bg-green-100 p-3">
                    <svg
                      className="size-5 text-green-600"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1"
                    >
                      <path d="M12 2v4l2 5h9l2-5h-4" />
                    </svg>
                  </div>
                </div>
              </div>

              {/* Failed Card */}
              <div className="rounded-lg border p-4 transition-colors hover:border-primary">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Failed</p>
                    <p className="text-2xl font-bold text-destructive tabular-nums">
                      {summary?.failed ?? 0}
                    </p>
                  </div>
                  <div className="rounded-lg bg-red-100 p-3">
                    <svg
                      className="size-5 text-red-600"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1"
                    >
                      <path d="M18 6L6 18M6 6l12 12" />
                    </svg>
                  </div>
                </div>
              </div>

              {/* Active Card */}
              <div className="rounded-lg border p-4 transition-colors hover:border-primary">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Active</p>
                    <p className="text-2xl font-bold text-ring tabular-nums">{activeCount}</p>
                  </div>
                  <div className="rounded-lg bg-primary/10 p-3">
                    <svg
                      className="size-5 text-primary"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1"
                    >
                      <circle cx="12" cy="12" r="10" />
                      <path d="M16 12a4 4 0 0 1-8 0" />
                    </svg>
                  </div>
                </div>
              </div>
            </div>

            {/* Job Table */}
            <div
              role="region"
              aria-label="Recent jobs"
              tabIndex={0}
              className="relative mt-6 overflow-x-auto"
            >
              <table className="w-full min-w-[25rem] text-left text-sm [&_td]:px-2 [&_td]:py-1 [&_td:first-child]:pl-0 [&_th]:px-2 [&_th]:py-1 [&_th:first-child]:pl-0">
                <thead>
                  <tr>
                    <th scope="col" className="text-xs font-medium text-muted-foreground">
                      Task
                    </th>
                    <th scope="col" className="text-xs font-medium text-muted-foreground">
                      Status
                    </th>
                    <th scope="col" className="text-xs font-medium text-muted-foreground">
                      Created
                    </th>
                    <th scope="col">
                      <span className="sr-only">Details</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {jobs.map((job) => (
                    <tr key={job.job_id} className="border-b">
                      <td className="font-medium">
                        {job.task?.substring(0, 40)}
                        {job.task?.length > 40 && '...'}
                      </td>
                      <td>
                        <span
                          className={`inline-flex items-center rounded px-2 text-xs ${
                            job.status === 'completed'
                              ? 'bg-green-100 text-primary-foreground'
                              : job.status === 'failed'
                                ? 'bg-red-100 text-primary-foreground'
                                : job.status === 'running'
                                  ? 'bg-primary/10 text-foreground'
                                  : 'bg-muted/10 text-muted-foreground'
                          }`}
                        >
                          {job.status}
                        </span>
                      </td>
                      <td className="whitespace-nowrap tabular-nums">
                        {formatDate(job.created_at)}
                      </td>
                      <td>
                        <button
                          onClick={() => (window.location.href = `/jobs/${job.job_id}`)}
                          className="flex items-center gap-1 text-sm underline underline-offset-1 hover:text-primary"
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
          </CardContent>
        </Card>
      </div>
    </main>
  )
}

function formatDate(dateStr: string | undefined | null) {
  if (!dateStr) return 'Not available'
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}/${date.getDate()}/${date.getFullYear()}`
}
