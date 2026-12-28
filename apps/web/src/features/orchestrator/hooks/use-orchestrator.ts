'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@oxii/api-client'

export function useOrchestratorExecution(jobId: string) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['orchestrator-execution', jobId],
    queryFn: async ({ signal }) => {
      const [job, events] = await Promise.all([
        api.getJob({ id: jobId, signal }),
        api.getJobEvents({ id: jobId, signal }),
      ])
      return {
        job_id: job.job_id,
        status: job.status,
        current_node: events.items.at(-1)?.workflow_node ?? null,
        graph_version: job.checkpoint?.graph_version ?? '',
        thread_id: job.checkpoint?.thread_id ?? '',
        result: job.result,
        errors: job.error ? [job.error] : [],
        checkpoint_id: job.checkpoint?.thread_id ?? null,
        execution_timeline: events.items
          .filter((event) => event.workflow_node)
          .map((event) => ({
            node: event.workflow_node ?? event.event_type,
            started_at: event.created_at,
            completed_at: null,
          })),
      }
    },
    enabled: Boolean(jobId),
    staleTime: 15_000,
    refetchInterval: 3000,
  })

  return {
    execution: data,
    isLoading,
    isError,
    error: isError ? (error instanceof Error ? error.message : 'Failed to load execution') : null,
  }
}

export function useOrchestratorSummary() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['orchestrator-summary'],
    queryFn: async ({ signal }) => {
      const summary = await api.getJobSummary({ signal })
      return {
        total_running: summary.by_status.running ?? 0,
        total_queued: summary.by_status.queued ?? 0,
        total_completed: summary.completed,
        total_failed: summary.failed,
      }
    },
    staleTime: 30_000,
  })

  return {
    summary: data,
    isLoading,
    isError,
    error: isError
      ? error instanceof Error
        ? error.message
        : 'Failed to load orchestrator summary'
      : null,
  }
}
