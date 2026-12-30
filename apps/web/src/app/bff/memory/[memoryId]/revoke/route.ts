import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { memoryRevokeBodySchema } from '@/features/memory/schemas/memory.schema'

export async function POST(
  request: Request,
  { params }: { params: Promise<{ memoryId: string }> },
): Promise<Response> {
  const { memoryId } = await params
  return handleIdempotentMutation({
    request,
    schema: memoryRevokeBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/memory/${encodeURIComponent(memoryId)}/revoke`,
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
