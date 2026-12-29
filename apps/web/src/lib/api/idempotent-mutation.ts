import 'server-only'

import type { ZodType } from 'zod'

import { isSameOriginRequest } from './csrf'
import { errorResponse, getRequestId, parseJsonBody } from './http'
import { readIdempotencyKey } from './idempotency'
import { handleRouteError } from './route-error'

export type MutationContext<T> = {
  body: T
  idempotencyKey: string
  requestId: string
}

export async function handleIdempotentMutation<T>(input: {
  request: Request
  schema: ZodType<T>
  execute: (context: MutationContext<T>) => Promise<Response>
}): Promise<Response> {
  const requestId = getRequestId(input.request)

  if (!isSameOriginRequest(input.request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }

  const idempotencyKey = readIdempotencyKey(input.request.headers)
  if (!idempotencyKey) {
    return errorResponse(
      400,
      'IDEMPOTENCY_KEY_REQUIRED',
      'Idempotency-Key must be a UUID',
      requestId,
    )
  }

  const parsed = await parseJsonBody(input.request, input.schema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    return await input.execute({ body: parsed.data, idempotencyKey, requestId })
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
