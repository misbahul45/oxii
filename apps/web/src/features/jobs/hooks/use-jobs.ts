'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@oxii/api-client'
import type { JobStatus } from '@/lib/types/api'

export function useJobsList(
  page = 1,
  pageSize = 10,
  statusFilter?: JobStatus | null,
) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['jobs-list', page, pageSize, statusFilter],
    queryFn: ({ signal }) => api.listJobs({ page, page_size: pageSize, status: statusFilter ?? undefined, signal }),
    staleTime: 30_000,
    refetchInterval: false,
  })

  return {
    jobs: data?.items || [],
    total: data?.total || 0,
    page: data?.page || 1,
    pageSize,
    totalPages: data ? Math.ceil(data.total / data.page_size) : 0,
    isLoading,
    isError,
    error: isError ? (error instanceof Error ? error.message : 'Failed to load jobs') : null,
  }
}

export function useJobDetail(jobId: string) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['job-detail', jobId],
    queryFn: ({ signal }) => api.getJob({ id: jobId, signal }),
    enabled: Boolean(jobId),
    staleTime: 30_000,
  })

  return {
    job: data,
    isLoading,
    isError,
    error: isError ? (error instanceof Error ? error.message : 'Failed to load job detail') : null,
  }
}

export function useJobEvents(jobId: string) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['job-events', jobId],
    queryFn: ({ signal }) => api.getJobEvents({ id: jobId, signal }),
    enabled: Boolean(jobId),
    staleTime: 30_000,
  })

  return {
    events: data?.items || [],
    isLoading,
    isError,
    error: isError ? (error instanceof Error ? error.message : 'Failed to load job events') : null,
  }
}

export function useJobSummary() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['job-summary'],
    queryFn: ({ signal }) => api.getJobSummary({ signal }),
    staleTime: 30_000,
  })

  return {
    summary: data,
    isLoading,
    isError,
    error: isError ? (error instanceof Error ? error.message : 'Failed to load job summary') : null,
  }
}
