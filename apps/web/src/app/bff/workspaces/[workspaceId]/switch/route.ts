import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId } from '@/lib/api/http'
import { readIdempotencyKey } from '@/lib/api/idempotency'
import { handleRouteError } from '@/lib/api/route-error'
import { rotateWorkspaceSession } from '@/lib/auth/workspace-session'
import {
  workspaceIdSchema,
  workspaceSwitchBodySchema,
} from '@/features/workspace/schemas/workspace.schema'

const MAX_JSON_BODY_BYTES = 65_536

export async function POST(
  request: Request,
  context: { params: Promise<{ workspaceId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  if (!isSameOriginRequest(request)) {
    return errorResponse(403, 'CSRF_REJECTED', 'Cross-site request rejected', requestId)
  }

  const idempotencyKey = readIdempotencyKey(request.headers)
  if (!idempotencyKey) {
    return errorResponse(
      400,
      'IDEMPOTENCY_KEY_REQUIRED',
      'Idempotency-Key must be a UUID',
      requestId,
    )
  }

  const { workspaceId } = await context.params
  const idResult = workspaceIdSchema.safeParse(workspaceId)
  if (!idResult.success) {
    return errorResponse(
      400,
      'INVALID_WORKSPACE_ID',
      'Workspace id must be a valid UUID',
      requestId,
    )
  }

  const contentLength = Number(request.headers.get('content-length') ?? '0')
  if (Number.isFinite(contentLength) && contentLength > MAX_JSON_BODY_BYTES) {
    return errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Request body is too large', requestId)
  }

  let body: Record<string, unknown> = {}
  const rawBody = await request.text().catch(() => '')
  if (new TextEncoder().encode(rawBody).byteLength > MAX_JSON_BODY_BYTES) {
    return errorResponse(413, 'PAYLOAD_TOO_LARGE', 'Request body is too large', requestId)
  }
  if (rawBody.trim().length > 0) {
    let parsedJson: unknown
    try {
      parsedJson = JSON.parse(rawBody)
    } catch {
      return errorResponse(400, 'INVALID_JSON', 'Request body must be valid JSON', requestId)
    }
    const parsedBody = workspaceSwitchBodySchema.safeParse(parsedJson)
    if (!parsedBody.success) {
      const firstIssue = parsedBody.error.issues[0]?.message ?? 'Request validation failed'
      return errorResponse(400, 'VALIDATION_ERROR', firstIssue, requestId)
    }
    body = parsedBody.data
  }

  try {
    return await rotateWorkspaceSession({
      path: `/api/v1/workspaces/${encodeURIComponent(idResult.data)}/switch`,
      body,
      idempotencyKey,
      requestId,
    })
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
