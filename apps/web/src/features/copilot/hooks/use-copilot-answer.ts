'use client'

import { useMutation } from '@tanstack/react-query'

import { askCopilot } from '../api/copilot.api'
import type { CopilotAskBody } from '../schemas/copilot.schema'

export function useCopilotAnswer() {
  return useMutation({
    mutationFn: (input: { body: CopilotAskBody; idempotencyKey?: string }) =>
      askCopilot(input.body, input.idempotencyKey ?? crypto.randomUUID()),
  })
}
