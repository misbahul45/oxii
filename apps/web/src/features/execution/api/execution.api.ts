import { bffRequest } from '@/lib/api/bff-client'

import {
  executionExecuteBodySchema,
  executionResultSchema,
  executionRetryBodySchema,
  executionRetryResultSchema,
  type ExecutionExecuteBody,
  type ExecutionResult,
  type ExecutionRetryBody,
  type ExecutionRetryResult,
} from '../schemas/execution.schema'

export async function executeAction(
  body: ExecutionExecuteBody,
  idempotencyKey: string,
): Promise<ExecutionResult> {
  const payload = executionExecuteBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/execution/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return executionResultSchema.parse(data)
}

export async function retryExecution(
  executionId: string,
  body: ExecutionRetryBody,
  idempotencyKey: string,
): Promise<ExecutionRetryResult> {
  const payload = executionRetryBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/executions/${encodeURIComponent(executionId)}/retry`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return executionRetryResultSchema.parse(data)
}
