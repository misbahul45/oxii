'use client'

import { useJobDetail } from '@/features/jobs/hooks/use-jobs'
import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { ExecutionTimeline } from '@/features/orchestrator/components/execution-timeline'
import { JobEvents } from '@/features/jobs/components/job-events'
import { bffRequest } from '@/lib/api/bff-client'
import { JobStatus } from '@/lib/types/api'
import { Sonner } from '@/components/ui/sonner'
import { useSearchParams, usePathname } from 'next/navigation'

interface JobDetailProps {
  onBack: () => void
}

export function JobDetailPage({ onBack }: JobDetailProps) {
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const jobId = searchParams.get('id')

  // Check auth
  useEffect(() => {
    requireAuth().catch(() => {
      const router = useRouter()
      router.replace('/login')
    })
  }, [pathname])

  const { job, isLoading, error } = useJobDetail(jobId || '')

  if (isLoading) {
    return (
      <main className="flex-1 flex items-center justify-center">
        <Loader2 className="animate-spin size-6" aria-hidden="true" />
        <p>Loading job detail...</p>
      </main>
    )
  }

  if (error || !job) {
    return (
      <main className="p-6">
        <p className="text-red-600">{error || 'Job not found'}</p>
      </main>
    )
  }

  const { events } = useJobEvents(jobId || '')

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto max-w-6xl">
        <Card>
          <CardHeader>
            <CardTitle>Job Details: {job.id}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
              {/* Job Metadata */}
              <div>
                <p className="text-sm text-muted-foreground">Task</p>
                <p className="font-medium break-all">{job.job.task}</p>

                <p className="text-sm text-muted-foreground mt-2">Status</p>
                <Badge
                  variant={
                    job.job.status === 'completed'
                      ? 'default'
                      : job.job.status === 'failed'
                        ? 'destructive'
                        : job.job.status === 'running'
                          ? 'secondary'
                          : 'outline'
                  }
                >
                  {job.job.status}
                </Badge>

                <p className="text-sm text-muted-foreground mt-2">Created</p>
                <p>{formatDate(job.job.created_at)}</p>

                <p className="text-sm text-muted-foreground mt-2">Updated</p>
                <p>{formatDate(job.job.updated_at)}</p>

                {job.job.started_at && (
                  <p className="text-sm text-muted-foreground mt-2">
                    Started: {formatDate(job.job.started_at)}
                  </p>
                )}

                {job.job.completed_at && (
                  <p className="text-sm text-muted-foreground mt-2">
                    Completed: {formatDate(job.job.completed_at)}
                  </p>
                )}

                {job.job.attempt_count && job.job.max_attempts && (
                  <p className="text-sm text-muted-foreground mt-2">
                    Attempts: {job.job.attempt_count}/{job.job.max_attempts}
                  </p>
                )}
              </div>

 {/* Execution Timeline */}
              <div>
                <ExecutionTimeline jobId={jobId || ''} />
              </div>

 {/* Job Events */}
              {events && events.length > 0 && (
                <div>
                  <p className="text-sm text-muted-foreground mt-2">Events</p>
                  <JobEvents jobEvents={events} />
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  )
}

function formatDate(dateStr: string | undefined | null) {
  if (!dateStr) return '—'
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}/${date.getDate()}/${date.getFullYear()}`
}