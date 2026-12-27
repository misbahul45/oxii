'use client'

import { useEffect, useState } from 'react'
import { bffRequest } from '@/lib/api/bff-client'
import { JobStatus } from '@/lib/types/api'
import { Loader2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'

interface CopilotPanelProps {
  jobId: string | null
  onRefresh: () => void
}

export function CopilotPanel({ jobId, onRefresh }: CopilotPanelProps) {
  const [status, setStatus] = useState<JobStatus | null>(null)
  const [result, setResult] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!jobId) {
      setStatus(null)
      setResult(null)
      return
    }

    const fetchStatus = async () => {
      setIsLoading(true)
      try {
        const response = await bffRequest<{
          job_id: string
          status: JobStatus
          attempt_count: number
          max_attempts: number
          result: string | null
          error: string | null
        }>(`/api/v1/jobs/${jobId}`)

        setStatus(response.status)
        setResult(response.result || null)
        setError(response.error || null)
      } catch (err: any) {
        setError(err instanceof Error ? err.message : 'Failed to fetch job status')
      } finally {
        setIsLoading(false)
      }
    }

    fetchStatus()
    const interval = setInterval(fetchStatus, 3000)
    return () => clearInterval(interval)
  }, [jobId])

  if (!jobId) {
    return (
      <div className="p-6 text-center text-muted-foreground">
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
        <p>Submit a task to see results here</p>
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="p-6 space-y-4">
        <Loader2 className="animate-spin size-6 margin-auto" aria-hidden="true" />
        <p>Processing job...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 bg-red-50 border border-red-200 rounded-md">
        <p className="text-red-600">{error}</p>
      </div>
    )
  }

  return (
    <div className="p-6 space-y-4">
      <div>
        <p className="text-sm text-muted-foreground">Status</p>
        <Badge
          variant={
            status === 'completed'
              ? 'default'
              : status === 'failed'
                ? 'destructive'
                : status === 'running'
                  ? 'secondary'
                  : 'outline'
          }
        >
          {status}
        </Badge>
      </div>

      {result && (
        <div>
          <p className="text-sm text-muted-foreground">Result</p>
          <p className="break-all">{result}</p>
        </div>
      )}

      <Button onClick={onRefresh} className="w-full">
        {isLoading ? (
          <>
            <Loader2 className="animate-spin mr-2 size-4" aria-hidden="true" />
            Refreshing…
          </>
        ) : (
          'Refresh Status'
        )}
      </Button>
    </div>
  )
}