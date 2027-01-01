'use client'

import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'

import { executeAction, retryExecution } from '../api/execution.api'
import type { ExecutionExecuteBody, ExecutionRetryBody } from '../schemas/execution.schema'

export function useExecuteAction() {
  return useMutation({
    mutationFn: (input: { body: ExecutionExecuteBody; idempotencyKey?: string }) =>
      executeAction(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Eksekusi selesai dan terverifikasi.'),
  })
}

export function useRetryExecution() {
  return useMutation({
    mutationFn: (input: {
      executionId: string
      body: ExecutionRetryBody
      idempotencyKey?: string
    }) =>
      retryExecution(input.executionId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Langkah gagal berhasil dilanjutkan.'),
  })
}
