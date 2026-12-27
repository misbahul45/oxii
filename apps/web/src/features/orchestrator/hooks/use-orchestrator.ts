'use client'

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { bffRequest } from '@/lib/api/bff-client'

export function useOrchestratorExecution(jobId: string) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['orchestrator-execution', jobId],
    queryFn: async () => {
      const response = await bffRequest<{
        job_id: string
        status: string
        current_node: string | null
        graph_version: string
        thread_id: string
        result: any | null
        errors: any[]
        checkpoint_id: string | null
        execution_timeline: Array<{
          node: string
          started_at: string
          completed_at: string | null
        }>
      }>(`/api/v1/jobs/${jobId}`)
      return response
    },
    staleTime: 15_000,
    refetchInterval: 3000,
  })

  useEffect(() => {
    // Sync with job cache when data changes
  }, [data])

  return {
    execution: data,
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load execution',
  }
}

export function useOrchestratorSummary() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['orchestrator-summary'],
    queryFn: async () => {
      const response = await bffRequest<{
        total_running: number
        total_queued: number
        total_completed: number
        total_failed: number
      }>('/api/v1/system/status')
      return response
    },
    staleTime: 30_000,
  })

  return {
    summary: data,
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load orchestrator summary',
  }
}