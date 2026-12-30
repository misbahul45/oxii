'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { confirmPreference, listMemories, revokePreference } from '../api/memory.api'
import type { MemoryConfirmBody, MemoryRevokeBody } from '../schemas/memory.schema'

export const MEMORY_LIST_QUERY_KEY = ['memory', 'list'] as const

export function useMemories(workspaceSlug: string | undefined) {
  return useQuery({
    queryKey: [...MEMORY_LIST_QUERY_KEY, workspaceSlug ?? ''] as const,
    queryFn: () => listMemories(workspaceSlug as string),
    enabled: Boolean(workspaceSlug),
    retry: false,
  })
}

export function useConfirmPreference() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: MemoryConfirmBody; idempotencyKey?: string }) =>
      confirmPreference(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: MEMORY_LIST_QUERY_KEY })
      toast.success('Preferensi berhasil dikonfirmasi.')
    },
  })
}

export function useRevokePreference() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { memoryId: string; body: MemoryRevokeBody; idempotencyKey?: string }) =>
      revokePreference(input.memoryId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: MEMORY_LIST_QUERY_KEY })
      toast.success('Preferensi berhasil dicabut.')
    },
  })
}
