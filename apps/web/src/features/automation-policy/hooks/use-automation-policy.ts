'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { activatePolicyRevision, createPolicyRequest, fetchPolicyOverview } from '../api/policy.api'
import type { ActivatePolicyRevisionInput, CreatePolicyInput } from '../schemas/policy.schema'

export const POLICY_QUERY_KEY = ['automation-policy'] as const

export function usePolicyOverview(params: { policyKey?: string; limit?: number; offset?: number }) {
  return useQuery({
    queryKey: [
      ...POLICY_QUERY_KEY,
      params.policyKey ?? 'spending_approval_limit',
      params.limit ?? 20,
      params.offset ?? 0,
    ],
    queryFn: () => fetchPolicyOverview(params),
    retry: false,
  })
}

export function useCreatePolicyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ input, idempotencyKey }: { input: CreatePolicyInput; idempotencyKey: string }) =>
      createPolicyRequest(input, idempotencyKey),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: POLICY_QUERY_KEY })
    },
  })
}

export function useActivatePolicyRevisionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      policyId,
      input,
      idempotencyKey,
    }: {
      policyId: string
      input: ActivatePolicyRevisionInput
      idempotencyKey: string
    }) => activatePolicyRevision(policyId, input, idempotencyKey),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: POLICY_QUERY_KEY })
    },
  })
}
