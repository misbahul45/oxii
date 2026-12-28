'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@oxii/api-client'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'

interface CopilotPanelProps {
  jobId: string | null
  onRefresh: () => void
}

export function CopilotPanel({ jobId, onRefresh }: CopilotPanelProps) {
  const {
    data: job,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['copilot-job', jobId],
    queryFn: ({ signal }) => api.getJob({ id: jobId ?? '', signal }),
    enabled: Boolean(jobId),
    refetchInterval: 3000,
  })

  if (!jobId) return <p>Submit a task to see results here</p>
  if (isLoading) return <p>Processing job...</p>
  if (error || !job)
    return (
      <p role="alert">{error instanceof Error ? error.message : 'Failed to fetch job status'}</p>
    )

  return (
    <div className="space-y-4 p-6">
      <div>
        <p>Status</p>
        <Badge>{job.status}</Badge>
      </div>
      {job.result ? (
        <pre className="overflow-auto">{JSON.stringify(job.result, null, 2)}</pre>
      ) : null}
      {job.error ? <p role="alert">{job.error.message}</p> : null}
      <Button onClick={onRefresh}>New task</Button>
    </div>
  )
}
