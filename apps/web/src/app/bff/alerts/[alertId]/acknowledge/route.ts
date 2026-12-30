import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { signalAcknowledgeBodySchema } from '@/features/signals/schemas/signals.schema'

export async function POST(
  request: Request,
  { params }: { params: Promise<{ alertId: string }> },
): Promise<Response> {
  const { alertId } = await params
  return handleIdempotentMutation({
    request,
    schema: signalAcknowledgeBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/alerts/${encodeURIComponent(alertId)}/acknowledge`,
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
