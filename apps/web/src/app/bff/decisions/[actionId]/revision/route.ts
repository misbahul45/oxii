import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { decisionRevisionBodySchema } from '@/features/decisions/schemas/decisions.schema'

export async function POST(
  request: Request,
  { params }: { params: Promise<{ actionId: string }> },
): Promise<Response> {
  const { actionId } = await params
  return handleIdempotentMutation({
    request,
    schema: decisionRevisionBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/workspace/approvals/${encodeURIComponent(actionId)}/revision`,
        {
          method: 'POST',
          body,
          backendToken: session.token,
          headers: { 'Idempotency-Key': idempotencyKey },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        result.status,
        requestId,
      )
    },
  })
}
