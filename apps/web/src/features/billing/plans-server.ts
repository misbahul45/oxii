import 'server-only'
import type { ZodType } from 'zod'
import { backendFetch, type BackendFetchOptions } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

export async function plansRequest(
  requestId: string,
  path: string,
  schema: ZodType,
  options: BackendFetchOptions = {},
) {
  try {
    const session = await getSession()
    if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Sign in required', requestId)
    if (session.role !== 'ADMIN') {
      return errorResponse(403, 'FORBIDDEN', 'Administrator access required', requestId)
    }
    const result = await backendFetch<unknown>(`/api/v1/plans${path}`, {
      ...options,
      backendToken: session.token,
      headers: { ...options.headers, 'x-request-id': requestId },
    })
    if (!schema.safeParse(result.data).success) {
      return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Invalid plan response', requestId)
    }
    const id = result.requestId ?? requestId
    return jsonResponse({ data: result.data, request_id: id }, result.status, id)
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
