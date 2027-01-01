'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import {
  activatePolicyRevision,
  approveDecision,
  listPolicies,
  listProposals,
  reauthenticate,
  requestRevision,
  setPolicyThreshold,
} from '../api/decisions.api'
import type {
  DecisionApproveBody,
  DecisionReauthBody,
  DecisionRevisionBody,
  PolicyActivateBody,
  PolicySetBody,
} from '../schemas/decisions.schema'

export const PROPOSALS_QUERY_KEY = ['decisions', 'proposals'] as const
export const POLICIES_QUERY_KEY = ['decisions', 'policies'] as const

export function useProposals(workspaceSlug: string | undefined) {
  return useQuery({
    queryKey: [...PROPOSALS_QUERY_KEY, workspaceSlug],
    queryFn: () => listProposals(workspaceSlug as string),
    enabled: Boolean(workspaceSlug),
  })
}

export function usePolicies(workspaceSlug: string | undefined) {
  return useQuery({
    queryKey: [...POLICIES_QUERY_KEY, workspaceSlug],
    queryFn: () => listPolicies(workspaceSlug as string),
    enabled: Boolean(workspaceSlug),
  })
}

export function useApproveDecision() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: DecisionApproveBody; idempotencyKey?: string }) =>
      approveDecision(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => {
      toast.success('Keputusan tercatat.')
      return queryClient.invalidateQueries({ queryKey: PROPOSALS_QUERY_KEY })
    },
  })
}

export function useReauthenticate() {
  return useMutation({
    gcTime: 0,
    mutationFn: (input: { body: DecisionReauthBody; idempotencyKey?: string }) =>
      reauthenticate(input.body, input.idempotencyKey ?? crypto.randomUUID()),
  })
}

export function useRequestRevision() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: {
      actionId: string
      body: DecisionRevisionBody
      idempotencyKey?: string
    }) => requestRevision(input.actionId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => {
      toast.success('Usulan dikembalikan untuk revisi.')
      return queryClient.invalidateQueries({ queryKey: PROPOSALS_QUERY_KEY })
    },
  })
}

export function useSetPolicyThreshold() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: PolicySetBody; idempotencyKey?: string }) =>
      setPolicyThreshold(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => {
      toast.success('Versi kebijakan baru aktif untuk usulan berikutnya.')
      return queryClient.invalidateQueries({ queryKey: POLICIES_QUERY_KEY })
    },
  })
}

export function useActivatePolicyRevision() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { policyId: string; body: PolicyActivateBody; idempotencyKey?: string }) =>
      activatePolicyRevision(
        input.policyId,
        input.body,
        input.idempotencyKey ?? crypto.randomUUID(),
      ),
    onSuccess: () => {
      toast.success('Revisi kebijakan diaktifkan.')
      return queryClient.invalidateQueries({ queryKey: POLICIES_QUERY_KEY })
    },
  })
}
