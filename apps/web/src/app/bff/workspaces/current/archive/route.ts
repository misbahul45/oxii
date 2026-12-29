import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { clearSessionCookie, getSession } from '@/lib/auth/session'
import { workspaceArchiveBodySchema } from '@/features/workspace/schemas/workspace.schema'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: workspaceArchiveBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>('/api/v1/workspaces/current/archive', {
        method: 'POST',
        body,
        backendToken: session.token,
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      await clearSessionCookie()
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        200,
        requestId,
      )
    },
  })
}
