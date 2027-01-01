import {
  notificationsListQuerySchema,
  notificationListDataSchema,
} from '@/features/notifications/schemas/notifications.schema'
import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { change, scope, settings, read, inboxSchema } from '@/features/notifications/schema'

async function forward(path: string, requestId: string, body?: unknown, key?: string) {
  const session = await getSession()
  if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  const result = await backendFetch<unknown>('/api/v1/workspace/notifications' + path, {
    backendToken: session.token,
    ...(key ? { method: 'POST', body, headers: { 'Idempotency-Key': key } } : {}),
  })
  const schema = path === '/requests' ? read : path === '/preferences' ? settings : inboxSchema
  const parsed = schema.safeParse(result.data)
  if (!parsed.success)
    return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Invalid notifications', requestId)
  return jsonResponse(
    { data: parsed.data, request_id: result.requestId ?? requestId },
    result.status,
    requestId,
  )
}

export async function GET(request: Request) {
  const id = getRequestId(request)
  if (!new URL(request.url).searchParams.has('workspace_slug')) {
    const query = parseSearchParams(request, notificationsListQuerySchema.strict(), id)
    if (!query.ok) return query.response
    const session = await getSession()
    if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', id)
    const params = new URLSearchParams()
    for (const [key, value] of Object.entries(query.data)) params.set(key, String(value))
    try {
      const result = await backendFetch<unknown>('/api/v1/notifications?' + params, {
        backendToken: session.token,
        headers: { 'x-request-id': id },
      })
      const parsed = notificationListDataSchema.safeParse(result.data)
      if (!parsed.success)
        return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Invalid notifications', id)
      return jsonResponse(
        { data: parsed.data, request_id: result.requestId ?? id },
        200,
        result.requestId ?? id,
      )
    } catch (error) {
      return handleRouteError(error, id)
    }
  }
  const query = parseSearchParams(request, scope, id)
  if (!query.ok) return query.response
  try {
    return await forward('?' + new URLSearchParams(query.data), id)
  } catch (error) {
    return handleRouteError(error, id)
  }
}
export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: change,
    execute: ({ body, idempotencyKey, requestId }) =>
      forward('notice_id' in body ? '/requests' : '/preferences', requestId, body, idempotencyKey),
  })
}
