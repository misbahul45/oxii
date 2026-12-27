'use client'

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { JobStatus } from '@/lib/types/api'
import { bffRequest } from '@/lib/api/bff-client'

export function useDashboardJobs(
  page = 1,
  pageSize = 10,
  statusFilter?: JobStatus
) {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['dashboard-jobs', page, pageSize, statusFilter],
    queryFn: async () => {
      const params = new URLSearchParams()
      params.append('page', page.toString())
      params.append('page_size', pageSize.toString())
      if (statusFilter) {
        params.append('status', statusFilter)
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
    // Refresh job cache when data changes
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

export function useDashboardSummary() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: async () => {
      const response = await bffRequest<{
        total: number
        by_status: Record<string, number>
        completed: number
        failed: number
        cancelled: number
      }>('/api/v1/jobs/summary')
      return response
    },
    staleTime: 30_000,
  })

  return {
    summary: data,
    isLoading,
    isError,
    error: error instanceof Error ? error.message : 'Failed to load summary',
  }
}