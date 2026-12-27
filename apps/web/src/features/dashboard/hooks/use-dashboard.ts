'use client'

import { useQuery } from '@tanstack/react-query'
import { api } from '@oxii/api-client'
import type { JobStatus } from '@/lib/types/api'

export function useDashboardJobs(
  page = 1,
  pageSize = 10,
  statusFilter?: JobStatus
) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['dashboard-jobs', page, pageSize, statusFilter],
    queryFn: ({ signal }) => api.listJobs({ page, page_size: pageSize, status: statusFilter, signal }),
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

export function useDashboardSummary() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: ({ signal }) => api.getJobSummary({ signal }),
    staleTime: 30_000,
  })

  return {
    summary: data,
    isLoading,
    isError,
    error: isError ? (error instanceof Error ? error.message : 'Failed to load summary') : null,
  }
}
