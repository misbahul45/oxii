import { z } from 'zod'
import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, jsonResponse, parseJsonBody } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { idempotencyKeySchema } from '@/lib/api/schemas'
import { getSession } from '@/lib/auth/session'

const workspace = z.string().trim().min(1).max(100)
const input = z.union([
  z.strictObject({
    workspace_slug: workspace,
    question: z.string().trim().min(3).max(1000),
    subject: z.string().trim().min(1).max(150),
  }),
  z.strictObject({ workspace_slug: workspace, version_id: z.uuid() }),
])

export async function POST(request: Request) {
  const id = getRequestId(request)
  if (process.env.APP_ENV !== 'development' || process.env.NODE_ENV !== 'development') {
    return errorResponse(404, 'NOT_FOUND', 'Unavailable', id)
  }
  const session = await getSession()
  if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Sign in required', id)
  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', id)
  }
  const parsed = await parseJsonBody(request, input, id)
  if (!parsed.ok) return parsed.response
  const body = parsed.data
  const key = idempotencyKeySchema.safeParse(request.headers.get('idempotency-key'))
  if (!key.success) return errorResponse(400, 'INVALID_KEY', 'Invalid request key', id)
  try {
    const result =
      'version_id' in body
        ? await backendFetch(
            `/api/v1/knowledge/versions/${body.version_id}?workspace_slug=${encodeURIComponent(body.workspace_slug)}`,
            { backendToken: session.token },
          )
        : await backendFetch(
            body.subject === 'retur' ? '/api/v1/copilot/requests' : '/api/v1/copilot/answers',
            {
              method: 'POST',
              body,
              backendToken: session.token,
              headers: { 'Idempotency-Key': key.data },
            },
          )
    return jsonResponse({ data: result.data, request_id: result.requestId ?? id }, 200, id)
  } catch (error) {
    return handleRouteError(error, id)
  }
}
