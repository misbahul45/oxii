'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { toast } from 'sonner'

import {
  BUSINESS_PROFILE_QUERY_KEY,
  WORKSPACE_QUERY_KEY,
} from '@/features/workspace/hooks/use-workspace'

import {
  confirmOnboarding,
  getOnboardingProfile,
  saveOnboardingProfile,
} from '../api/onboarding.api'
import type {
  OnboardingConfirmationBody,
  OnboardingProfileBody,
} from '../schemas/onboarding.schema'

export const ONBOARDING_PROFILE_QUERY_KEY = ['onboarding', 'profile'] as const

export function useOnboardingProfile() {
  return useQuery({
    queryKey: ONBOARDING_PROFILE_QUERY_KEY,
    queryFn: getOnboardingProfile,
    retry: false,
    refetchOnWindowFocus: false,
  })
}

export function useSaveOnboardingProfile() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: OnboardingProfileBody; idempotencyKey: string }) =>
      saveOnboardingProfile(input.body, input.idempotencyKey),
    onSuccess: async (data) => {
      queryClient.setQueryData(ONBOARDING_PROFILE_QUERY_KEY, data)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: BUSINESS_PROFILE_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
      ])
      toast.success('Draf profil tersimpan.')
      router.refresh()
    },
  })
}

export function useConfirmOnboarding() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: OnboardingConfirmationBody; idempotencyKey: string }) =>
      confirmOnboarding(input.body, input.idempotencyKey),
    onSuccess: async (data) => {
      queryClient.setQueryData(ONBOARDING_PROFILE_QUERY_KEY, data)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: BUSINESS_PROFILE_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
      ])
      toast.success('Bisnis terkonfirmasi.')
      router.refresh()
    },
  })
}
