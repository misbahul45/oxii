'use client'

import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'

import { acknowledgeSignal, reviewSignal } from '../api/signals.api'
import type { SignalAcknowledgeBody, SignalReviewBody } from '../schemas/signals.schema'

export function useReviewSignal() {
  return useMutation({
    mutationFn: (input: { body: SignalReviewBody; idempotencyKey?: string }) =>
      reviewSignal(input.body, input.idempotencyKey ?? crypto.randomUUID()),
  })
}

export function useAcknowledgeSignal() {
  return useMutation({
    mutationFn: (input: {
      alertId: string
      body: SignalAcknowledgeBody
      idempotencyKey?: string
    }) =>
      acknowledgeSignal(input.alertId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Sinyal berhasil diakui.'),
  })
}
