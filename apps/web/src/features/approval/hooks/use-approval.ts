'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { fetchApprovals, submitApprovalDecision, submitRevisionRequest } from '../api/approval.api'
import type {
  ApprovalStatus,
  DecideApprovalInput,
  RequestRevisionPayload,
} from '../schemas/approval.schema'

export const APPROVALS_QUERY_KEY = ['approvals'] as const

export function useApprovalsList(params: {
  status?: ApprovalStatus | 'all'
  limit?: number
  offset?: number
}) {
  return useQuery({
    queryKey: [
      ...APPROVALS_QUERY_KEY,
      params.status ?? 'all',
      params.limit ?? 20,
      params.offset ?? 0,
    ],
    queryFn: () => fetchApprovals(params),
    retry: false,
  })
}

export function useSubmitApprovalDecisionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      input,
      idempotencyKey,
    }: {
      input: DecideApprovalInput
      idempotencyKey: string
    }) => submitApprovalDecision(input, idempotencyKey),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: APPROVALS_QUERY_KEY })
    },
  })
}

export function useSubmitRevisionRequestMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      approvalId,
      input,
      idempotencyKey,
    }: {
      approvalId: string
      input: RequestRevisionPayload
      idempotencyKey: string
    }) => submitRevisionRequest(approvalId, input, idempotencyKey),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: APPROVALS_QUERY_KEY })
    },
  })
}
