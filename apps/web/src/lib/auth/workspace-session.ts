import 'server-only'

import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { RouteError } from '@/lib/api/route-error'
import { getSession, setSessionCookie } from '@/lib/auth/session'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'
import { getServerConfig } from '@/lib/env'
import { workspaceSessionUpstreamSchema } from '@/features/workspace/schemas/workspace.schema'

export async function rotateWorkspaceSession(input: {
  path: string
  body: unknown
  idempotencyKey: string
  requestId: string
}): Promise<Response> {
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', input.requestId)
  }

  const result = await backendFetch<unknown>(input.path, {
    method: 'POST',
    body: input.body,
    backendToken: session.token,
    headers: { 'Idempotency-Key': input.idempotencyKey },
  })

  const parsed = workspaceSessionUpstreamSchema.safeParse(result.data)
  if (!parsed.success) {
    throw new RouteError(502, 'UPSTREAM_INVALID_RESPONSE', 'Workspace session response was invalid')
  }

  const config = getServerConfig()
  const payload = createSessionPayload({
    user: {
      id: session.sub,
      tenant_id: parsed.data.workspace.tenant_id,
      email: session.email,
      role: parsed.data.workspace.membership_role,
    },
    backendToken: parsed.data.token,
    ttlSeconds: config.sessionTtlSeconds,
  })
  const cookieToken = await signSessionToken(payload, config.sessionSecret)
  await setSessionCookie(cookieToken, config.sessionTtlSeconds)

  return jsonResponse(
    {
      data: {
        status: parsed.data.status,
        session_id: parsed.data.session_id,
        event_type: parsed.data.event_type,
        workspace: parsed.data.workspace,
      },
      request_id: result.requestId ?? input.requestId,
    },
    200,
    input.requestId,
  )
}
