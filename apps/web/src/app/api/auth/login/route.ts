import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import {
  errorResponse,
  getRequestId,
  jsonResponse,
  parseJsonBody,
} from '@/lib/api/http'
import { handleRouteError, RouteError } from '@/lib/api/route-error'
import { loginBodySchema, loginResponseDataSchema } from '@/lib/api/schemas'
import { setSessionCookie } from '@/lib/auth/session'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'
import { getServerConfig } from '@/lib/env'

export async function POST(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }
  const parsed = await parseJsonBody(request, loginBodySchema, requestId)
  if (!parsed.ok) return parsed.response

  try {
    const result = await backendFetch<unknown>('/api/v1/auth/login', {
      method: 'POST',
      body: parsed.data,
    })
    const loginData = loginResponseDataSchema.safeParse(result.data)
    if (!loginData.success) {
      throw new RouteError(502, 'UPSTREAM_INVALID_RESPONSE', 'Login response was invalid')
    }
    const config = getServerConfig()
    const payload = createSessionPayload({
      user: loginData.data.user,
      backendToken: loginData.data.token,
      ttlSeconds: config.sessionTtlSeconds,
    })
    const token = await signSessionToken(payload, config.sessionSecret)
    await setSessionCookie(token, config.sessionTtlSeconds)
    return jsonResponse(
      {
        data: { user: loginData.data.user },
        request_id: result.requestId ?? requestId,
      },
      200,
      requestId,
    )
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
