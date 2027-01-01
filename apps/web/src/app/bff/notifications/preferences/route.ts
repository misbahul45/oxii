import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { updateNotificationPreferencesSchema } from '@/features/notifications/schemas/notifications.schema'

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const result = await backendFetch<unknown>('/api/v1/notifications/preferences', {
      backendToken: session.token,
      headers: { 'x-request-id': requestId },
    })
    return jsonResponse(
      { data: result.data, request_id: result.requestId ?? requestId },
      200,
      result.requestId ?? requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  return handleIdempotentMutation({
    request,
    schema: updateNotificationPreferencesSchema,
    execute: async ({ body, idempotencyKey, requestId: mutationRequestId }) => {
      const result = await backendFetch<unknown>('/api/v1/notifications/preferences', {
        method: 'POST',
        backendToken: session.token,
        body,
        headers: {
          'Idempotency-Key': idempotencyKey,
          'x-request-id': mutationRequestId,
        },
      })
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? mutationRequestId },
        200,
        result.requestId ?? mutationRequestId,
      )
    },
  })
}
