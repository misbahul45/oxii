'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { getPreferences, resetPreferences, savePreferences } from '../api/personalization.api'
import type {
  PersonalizationResetBody,
  PersonalizationSaveBody,
} from '../schemas/personalization.schema'

export const PERSONALIZATION_QUERY_KEY = ['personalization'] as const

export function usePreferences(workspaceSlug: string | undefined) {
  return useQuery({
    queryKey: [...PERSONALIZATION_QUERY_KEY, workspaceSlug ?? ''] as const,
    queryFn: () => getPreferences(workspaceSlug as string),
    enabled: Boolean(workspaceSlug),
    retry: false,
  })
}

export function useSavePreferences() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: PersonalizationSaveBody; idempotencyKey?: string }) =>
      savePreferences(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: PERSONALIZATION_QUERY_KEY })
      toast.success('Preferensi berhasil disimpan.')
    },
  })
}

export function useResetPreferences() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: PersonalizationResetBody; idempotencyKey?: string }) =>
      resetPreferences(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: PERSONALIZATION_QUERY_KEY })
      toast.success('Preferensi berhasil diatur ulang ke bawaan.')
    },
  })
}
