import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { businessProfileUpdateBodySchema } from '@/features/workspace/schemas/workspace.schema'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const result = await backendFetch<unknown>('/api/v1/profile', {
      backendToken: session.token,
      headers: { 'x-request-id': requestId },
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      result.status,
      result.requestId ?? requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: businessProfileUpdateBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>('/api/v1/profile', {
        method: 'POST',
        body,
        backendToken: session.token,
        headers: {
          'Idempotency-Key': idempotencyKey,
          'x-request-id': requestId,
        },
      })
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        result.status,
        result.requestId ?? requestId,
      )
    },
  })
}
