'use client'

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { JobStatus } from '@/lib/types/api'
import { bffRequest } from '@/lib/api/bff-client'

export function useJobsList(
  page = 1,
  pageSize = 10,
  statusFilter?: JobStatus | null,
  userId?: string | null
) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['jobs-list', page, pageSize, statusFilter, userId],
    queryFn: async () => {
      const params = new URLSearchParams()
      params.append('page', page.toString())
      params.append('page_size', pageSize.toString())
      if (statusFilter) {
        params.append('status', statusFilter)
      }
      if (userId) {
        params.append('user_id', userId)
      }
      const response = await bffRequest<{
        items: any[]
        total: number
        page: number
        page_size: number
      }>(`/api/v1/jobs?${params.toString()}`)
      return response
    },
    staleTime: 30_000,
    refetchInterval: false,
  })

  useEffect(() => {
    // Sync job list with dashboard
  }, [data])

  return {
    jobs: data?.items || [],
    total: data?.total || 0,
    page: data?.page || 1,
    pageSize,
    totalPages: data ? Math.ceil(data.total / data.page_size) : 0,
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load jobs',
  }
}

export function useJobDetail(jobId: string) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['job-detail', jobId],
    queryFn: async () => {
      const response = await bffRequest<{
        job_id: string
        task: string
        job_type: string
        status: JobStatus
        attempt_count: number
        max_attempts: number
        created_at: string
        updated_at: string
        started_at?: string
        completed_at?: string
        result: any | null
        error: { code: string; message: string } | null
        checkpoint: {
          thread_id: string
          graph_version: string
          run_id?: string | null
          status?: string | null
        } | null
        timing: {
          duration_ms?: number | null
          attempt_count: number
          max_attempts: number
        } | null
        events: any[]
      }>(`/api/v1/jobs/${jobId}`)
      return response
    },
    staleTime: 30_000,
  })

  useEffect(() => {
    // Sync job detail with summary
  }, [data])

  return {
    job: data,
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load job detail',
  }
}

export function useJobEvents(jobId: string) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['job-events', jobId],
    queryFn: async () => {
      const response = await bffRequest<{
        items: any[]
      }>(`/api/v1/jobs/${jobId}/events`)
      return response
    },
    staleTime: 30_000,
  })

  return {
    events: data?.items || [],
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load job events',
  }
}

export function useJobSummary(
  userId?: string | null
) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['job-summary', userId],
    queryFn: async () => {
      const params = new URLSearchParams()
      if (userId) {
        params.append('user_id', userId)
      }
      const response = await bffRequest<{
        total: number
        by_status: Record<string, number>
        completed: number
        failed: number
        cancelled: number
        active: number
      }>(`/api/v1/jobs/summary?${params.toString()}`)
      return response
    },
    staleTime: 30_000,
  })

  return {
    summary: data,
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load job summary',
  }
}