'use client'

import { useParams } from 'next/navigation'
import Link from 'next/link'

import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { useJobDetail, useJobEvents } from '@/features/jobs/hooks/use-jobs'
import { formatDate } from '@/lib/format'

export function JobDetailPage() {
  const params = useParams<{ id: string }>()
  const { job, isLoading, error } = useJobDetail(params.id)
  const { events, error: eventsError } = useJobEvents(params.id)

  if (isLoading) return <p>Loading job detail...</p>
  if (error || !job) return <p role="alert">{error ?? 'Job not found'}</p>

  return (
    <main className="mx-auto w-full max-w-6xl p-6">
      <Link href="/jobs">Back to jobs</Link>
      <Card className="mt-4">
        <CardHeader>
          <h1 className="type-page-heading">Job details</h1>
        </CardHeader>
        <CardContent className="space-y-3">
          <p>Task: {job.task}</p>
          <p>Status: {job.status}</p>
          <p className="tabular-nums">Created: {formatDate(job.created_at)}</p>
          <p className="tabular-nums">Updated: {formatDate(job.updated_at)}</p>
          <p className="tabular-nums">
            Attempts: {job.attempt_count}/{job.max_attempts}
          </p>
          {job.result ? (
            <pre className="overflow-auto font-mono text-sm leading-relaxed">
              {JSON.stringify(job.result, null, 2)}
            </pre>
          ) : null}
          {job.error ? <p role="alert">{job.error.message}</p> : null}
          <h2 className="text-lg leading-snug font-semibold">Events</h2>
          {eventsError ? <p role="alert">{eventsError}</p> : null}
          {!eventsError && events.length === 0 ? <p>No events</p> : null}
          <ul>
            {events.map((event) => (
              <li key={event.event_id}>{event.event_type}</li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </main>
  )
}
