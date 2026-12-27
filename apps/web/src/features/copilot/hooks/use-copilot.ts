'use client'

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { toast } from 'sonner'
import { useRouter } from 'next/navigation'
import { bffRequest } from '@/lib/api/bff-client'
import { JobStatus } from '@/lib/types/api'

export function useCopilot() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const [isRunning, setIsRunning] = useState(false)
  const [lastResult, setLastResult] = useState<string | null>(null)
  const [lastError, setLastError] = useState<string | null>(null)

  const submitTask = useMutation({
    mutationFn: async (task: string) => {
      if (!task.trim()) {
        throw new Error('Task must not be empty')
      }
      setIsRunning(true)
      setLastError(null)
      const response = await bffRequest<{
        job_id: string
        status: JobStatus
        request_id: string
      }>('/api/v1/jobs', {
        method: 'POST',
        body: { task },
      })
      return response
    },
    onSuccess: (data) => {
      toast.success(`Job submitted: ${data.request_id}`)
      setIsRunning(false)
      // Refresh job data
      queryClient.invalidateQueries({ queryKey: ['dashboard-jobs'] })
    },
    onError: (error) => {
      setLastError(error instanceof Error ? error.message : 'Failed to submit task')
      toast.error(error instanceof Error ? error.message : 'Failed to submit task')
      setIsRunning(false)
    },
  })

  const getJobStatus = async (jobId: string) => {
    const response = await bffRequest<{
      job_id: string
      status: JobStatus
      attempt_count: number
      max_attempts: number
      result: string | null
      error: string | null
    }>(`/api/v1/jobs/${jobId}`)
    return response
  }

  return {
    submitTask,
    isRunning,
    lastResult,
    lastError,
    getJobStatus,
  }
}