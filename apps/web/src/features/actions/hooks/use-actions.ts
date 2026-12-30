'use client'

import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'

import { cancelAction, proposePriceChange } from '../api/actions.api'
import type { ActionCancelBody, ActionProposeBody } from '../schemas/actions.schema'

export function useProposePriceChange() {
  return useMutation({
    mutationFn: (input: { body: ActionProposeBody; idempotencyKey?: string }) =>
      proposePriceChange(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Usulan perubahan harga berhasil dibuat.'),
  })
}

export function useCancelAction() {
  return useMutation({
    mutationFn: (input: { actionId: string; body: ActionCancelBody; idempotencyKey?: string }) =>
      cancelAction(input.actionId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Usulan berhasil dibatalkan.'),
  })
}
