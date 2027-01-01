import 'server-only'
import type { ZodType } from 'zod'
import { backendFetch, type BackendFetchOptions } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

async function domainRequest(
  base: string,
  requestId: string,
  path: string,
  schema: ZodType,
  options: BackendFetchOptions = {},
) {
  try {
    const session = await getSession()
    if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Sign in required', requestId)
    const result = await backendFetch<unknown>(`${base}${path}`, {
      ...options,
      backendToken: session.token,
      headers: { ...options.headers, 'x-request-id': requestId },
    })
    if (!schema.safeParse(result.data).success) {
      return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Invalid billing response', requestId)
    }
    const id = result.requestId ?? requestId
    return jsonResponse({ data: result.data, request_id: id }, result.status, id)
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}

export function billingRequest(
  requestId: string,
  path: string,
  schema: ZodType,
  options: BackendFetchOptions = {},
) {
  return domainRequest('/api/v1/billing', requestId, path, schema, options)
}

export function paymentsRequest(
  requestId: string,
  path: string,
  schema: ZodType,
  options: BackendFetchOptions = {},
) {
  return domainRequest('/api/v1/payments', requestId, path, schema, options)
}
